import time
import email_service
import data_analyzer
import config
import os
import threading

# Shared Memory
session_memory = [] # List of { 'file_path': str, 'filename': str, 'email_body': str, 'sender': str }
ACTIVE_PROMPT = None # Global variable to store current user rule

def poll_emails_background():
    """
    Runs in a background thread to fetch new emails every 30 seconds.
    If ACTIVE_PROMPT is set, automatically analyzes new files.
    """
    global ACTIVE_PROMPT
    
    while True:
        try:
            # print("\n[Background] Checking for new emails...") # Optional: noisy
            unread_msgs = email_service.fetch_unread_emails()
            
            if unread_msgs:
                print(f"\n✨ [Background] {len(unread_msgs)} NEW email(s) detected!")
                
                for msg in unread_msgs:
                    sender = msg["From"]
                    email_body = email_service.get_email_body(msg)
                    attachments = email_service.save_attachments(msg, config.DOWNLOAD_FOLDER)
                    
                    for file_path in attachments:
                        if file_path.endswith(".xlsx"):
                            filename = os.path.basename(file_path)
                            print(f"   📥 New Excel downloaded: {filename}")
                            
                            # ACTIVE MONITORING LOGIC
                            if ACTIVE_PROMPT:
                                print(f"   ⚡ OTOMATİK ANALİZ BAŞLATILIYOR (Kural: '{ACTIVE_PROMPT}')")
                                
                                # 1. Smart Filtering
                                is_relevant = True
                                relevant_files = data_analyzer.select_relevant_files(ACTIVE_PROMPT, email_body, [filename])
                                if filename not in relevant_files:
                                    print(f"   🚫 Dosya elendi (Konu dışı veya hatalı).")
                                    continue
                                
                                # 2. Analysis
                                analysis_result = data_analyzer.analyze_excel_with_gemini(file_path, custom_instruction=ACTIVE_PROMPT)
                                
                                # 3. Alerting
                                if analysis_result.get("is_critical"):
                                    print("      🚨 RİSK TESPİT EDİLDİ! Mail gönderiliyor...")
                                    subject = f"KRİTİK UYARI: {sender} - {ACTIVE_PROMPT}"
                                    body = f"""
                                    OTOMATİK TAKİP SİSTEMİ
                                    Aktif Kural: "{ACTIVE_PROMPT}"
                                    
                                    Tespit Edilen Kritik Durum:
                                    Dosya: {filename}
                                    Kimden: {sender}
                                    
                                    Detaylar:
                                    {analysis_result.get('reason')}
                                    """
                                    email_service.send_alert(config.ALERT_RECIPIENT, subject, body)
                                else:
                                    print("      ✅ Temiz (Risk bulunamadı).")
                            else:
                                print("   ℹ️ Aktif kural yok, analiz yapılmadı. (Dosya kaydedildi)")
                            
                            # Keep in memory just in case user wants to query later (optional)
                            session_memory.append({
                                "file_path": file_path,
                                "filename": filename,
                                "email_body": email_body,
                                "sender": sender
                            })
            
            time.sleep(30)
        except Exception as e:
            print(f"[Background Error] {e}")
            time.sleep(30)

def main():
    global ACTIVE_PROMPT
    print("Agent started. Press Ctrl+C to stop.")
    print("✅ Sistem Hazır! Yeni mailler bekleniyor...")
    
    # Start Background Thread
    poll_thread = threading.Thread(target=poll_emails_background, daemon=True)
    poll_thread.start()
    print("📡 Arka plan dinleme modu aktif (30sn periyot).")
    print("-" * 50)
    print("Bu sistem 'Ayarla ve Unut' mantığıyla çalışır.")
    print("Bir analiz kuralı girdiğinizde, Agent bunu hafızaya alır ve")
    print("yeni gelen HER maile otomatik uygular.")
    print("-" * 50)

    # Interactive Loop (Updates the Global Prompt)
    try:
        while True:
            current_status = f"(Mevcut Kural: '{ACTIVE_PROMPT}')" if ACTIVE_PROMPT else "(Kural Yok - Sistem Boşta)"
            print(f"\n{current_status}")
            new_prompt = input("💬 Yeni Analiz Kuralı Girin (Çıkış 'q', Kuralı Sil 'c'): ").strip()
            
            if new_prompt.lower() == 'q':
                break
            
            if new_prompt.lower() == 'c':
                ACTIVE_PROMPT = None
                print("🛑 Kural silindi. Otomatik analiz durduruldu.")
                continue
            
            if not new_prompt:
                continue

            ACTIVE_PROMPT = new_prompt
            print(f"✅ Yeni Kural Aktif Edildi: '{ACTIVE_PROMPT}'")
            print("🚀 Artık gelen tüm mailler bu kurala göre taranacak!")
            print("   (Siz beklerken ben arka planda çalışıyorum...)")

    except KeyboardInterrupt:
        print("Stopping agent...")
        return
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    main()
