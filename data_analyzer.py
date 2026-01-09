import pandas as pd
import google.generativeai as genai
import config
import json
import os

# Configure Gemini API
if config.GEMINI_API_KEY:
    genai.configure(api_key=config.GEMINI_API_KEY)

def select_relevant_files(user_prompt, email_body, file_list):
    """
    Uses Gemini to select which files are relevant for the given user prompt.
    Returns a list of filenames that should be processed.
    """
    if not file_list:
        return []
    
    # REMOVED OPTIMIZATION: Even if there is only 1 file, we must check for Spam/Gibberish/Topic Mismatch.
    # if len(file_list) == 1:
    #    return file_list

    prompt = f"""
    You are an intelligent file router. 
    User is asking to analyze specific data based on a prompt.
    Email Body provides context on what the attachments contain.
    
    User Prompt: "{user_prompt}"
    Email Body: "{email_body[:500]}" (Truncated)
    Available Files: {file_list}
    
    Task: Return a JSON list of filenames from 'Available Files' that are RELEVANT to the User Prompt.
    
    CRITICAL FILTERS:
    1. If the Email Body says a file is "faulty", "incorrect", "old", "ignore", "hatalı", "yanlış", "bozuk" or "kullanma", you MUST EXCLUDE it.
    2. **TOPIC MISMATCH**: If the User Prompt asks for a specific topic (e.g. "iPhone Stock") and the Email Body is about a COMPLETELY DIFFERENT topic (e.g. "Hotel Prices", "Dinner Menu", "Car Repairs"), **EXCLUDE ALL FILES**.
       - The context must match. Don't analyze a "Hotel" file for "iPhone" questions.
    3. **GIBBERISH/SPAM CHECK**: If the email contains random keysmashing (e.g. "asdasd", "qweqwe", "sdfsdf"), repetitive nonsense, or has NO semantic meaning, **EXCLUDE ALL FILES**.
    4. Only include files that match the intent.
    
    If explicit exclusion is found OR the body is meaningless/spam OR the topic is unrelated, return an EMPTY list [].
    
    Return pure JSON:
    ["filename1.xlsx", "filename2.xlsx"]
    """
    
    try:
        model = genai.GenerativeModel('gemini-2.0-flash')
        response = model.generate_content(prompt)
        
        text_response = response.text.strip()
        if text_response.startswith("```json"):
            text_response = text_response[7:-3]
        elif text_response.startswith("```"):
            text_response = text_response[3:-3]
            
        selected_files = json.loads(text_response)
        
        # Validate that returned files actually exist in the original list
        valid_files = [f for f in selected_files if f in file_list]
        
        # BUG FIX: Previously we returned file_list if valid_files was empty.
        # But if Gemini explicitly returns [] (because of spam), we MUST return [].
        return valid_files 

    except Exception as e:
        print(f"Error selecting files: {e}")
        return file_list # Fallback to all on error

def analyze_excel_with_gemini(file_path, custom_instruction=None):
    """
    Analyzes Excel data using Gemini API with a hybrid approach (Python keywords + AI).
    Accepts an optional 'custom_instruction' to guide the AI's focus.
    """
    try:
        # Read Excel
        df = pd.read_excel(file_path)
        
        # Convert to string representation (limit to first 100 rows to catch more data)
        data_str = df.head(100).to_markdown(index=False)
        
        # PRE-CHECK: Python Keyword Search
        keywords_turkish = ["KRİTİK", "RİSK", "ACİL", "SORUN", "GECİKME", "İPTAL"]
        keywords_english = ["CRITICAL", "RISK", "URGENT", "ISSUE", "DELAY", "CANCEL"]
        all_keywords = keywords_turkish + keywords_english
        
        found_keywords = []
        data_upper = data_str.upper()
        for kw in all_keywords:
            if kw in data_upper:
                found_keywords.append(kw)
        
        # Context Construction
        forced_context = ""
        if found_keywords and not custom_instruction:
            # Only force general keywords if there is NO specific user instruction.
            # If user asks for X, we shouldn't force Y just because it says 'Critical'.
            forced_context = f"IMPORTANT: The following critical keywords were found in the document: {found_keywords}. You MUST mark this as critical."
            
        # Dynamic Prompt Construction
        if custom_instruction:
             # Strict User Mode
             prompt_instructions = f"""
             USER STRICT INSTRUCTION: "{custom_instruction}"
             
             Your Goal: Identify critical situations ONLY if they relate to the USER STRICT INSTRUCTION.
             
             Rules:
             1. Filter the data based on the User's specific criteria.
             2. IGNORE general "Critical", "Risk" or "Urgent" flags if they are NOT related to the User Instruction.
             3. If the User Instruction is asking about specific dates, numbers, or categories, strictly adhere to them.
             
             Example: If User asks "Check Stock < 50", DO NOT report a "Late Delivery" issue unless it affects stock, even if it is marked "Critical".
             """
        else:
             # General Audit Mode (Default)
             prompt_instructions = f"""
             Task: Analyze the data for ANY critical business situations.
             
             Definition of CRITICAL (Trigger an alert if ANY of these are true):
             - Any row containing the words "KRİTİK", "RİSK", "ACİL", "SORUN", "GECİKME" (Case insensitive).
             - Any negative trend in revenue/budget or mentions of financial loss.
             - "Missed", "Late", "Overdue" deadlines.
             - Any explicit "CRITICAL" or "URGENT" flags.
             
             {forced_context}
             """

        prompt = f"""
        You are an AI Business Analyst. Analyze the following data from an Excel file.
        The data might be in **Turkish** or English.
        
        {prompt_instructions}
        
        Data:
        {data_str}
        
        Instructions:
        1. **DATA QUALITY CHECK**: Before analyzing, look at the data content. 
           - If the data appears to be meaningless gibberish (e.g. "asdasd"), random keys, or scrambled text, STOP.
           - If the data contains mostly ERROR CODES like "#REF!", "#N/A", "#VALUE!", "Error", "Failed", or explicitly states "Data Invalid", "Corrupted", "Test Data" (in Turkish: "Hatalı Veri", "Bozuk", "Test Verisi"), STOP.
           - Return "is_critical": false and "reason": "Data source appears to be faulty, corrupted, or contains error codes. Analysis skipped.".
        2. Scan the ENTIRE provided data for critical issues based on the rules above.
        3. Do NOT summarize. List each distinct issue separately.
        
        Return your analysis in this JSON format:
        {{
            "is_critical": boolean,
            "findings": [
                "Row X: [Issue Description in Turkish matching the User Instruction]",
                "Row Y: [Issue Description in Turkish matching the User Instruction]"
            ]
        }}
        """
        
        model = genai.GenerativeModel('gemini-2.0-flash')
        response = model.generate_content(prompt)
        
        # Clean response to ensure it's valid JSON
        text_response = response.text.strip()
        if text_response.startswith("```json"):
            text_response = text_response[7:-3]
        elif text_response.startswith("```"):
            text_response = text_response[3:-3]
            
        result = json.loads(text_response)
        
        # Handle case where Gemini returns a list e.g. [{"is_critical":...}]
        if isinstance(result, list):
            result = result[0] if result else {}
            
        # Convert 'findings' list to a single 'reason' string for compatibility
        if "findings" in result and isinstance(result["findings"], list):
            result["reason"] = "\n".join(result["findings"])
        elif "reason" not in result:
             result["reason"] = "No specific reason provided."

        # FAILSAFE: Only apply failsafe in General Mode or if keywords align with instruction (hard to know).
        # We will disable the forced keyword override if custom_instruction is set, 
        # because the user explicitly said "only things according to prompt".
        if found_keywords and not custom_instruction:
             if not result.get("is_critical"):
                 result["is_critical"] = True
                 existing_reason = result.get("reason", "")
                 result["reason"] = f"Otomatik Tarama: Dosyada şu kelimeler tespit edildi: {', '.join(found_keywords)}.\n" + existing_reason
             
        return result

    except Exception as e:
        print(f"Error analyzing data with Gemini: {e}")
        # Return a safe dictionary so logic doesn't crash
        return {"is_critical": False, "reason": f"Error during analysis: {str(e)}"}
