# 📧 AI Email Analysis & Monitoring Agent

This project is an intelligent background agent that continuously monitors your email inbox for Excel attachments. It uses **Google Gemini 2.0 Flash** to analyze data based on dynamic, user-defined rules and instantly sends alerts if critical business conditions (risks, delays, stock issues, etc.) are detected.

## 🚀 Key Features

*   **Real-Time Monitoring**: Checks for new emails every 30 seconds (IMAP).
*   **Dynamic Rules**: Define analysis rules on the fly via CLI (e.g., "Alert if budget deviation > 10%").
*   **Smart Filtering**: automatically ignores spam, faulty files, or irrelevant content using AI.
*   **Context-Aware Analysis**: Analyzes Excel files against your specific rule using Google Gemini.
*   **Instant Alerts**: Sends a warning email if a critical issue is found.

## 🛠️ Installation

1.  **Clone the Repository**
    ```bash
    git clone https://github.com/yourusername/your-repo-name.git
    cd your-repo-name
    ```

2.  **Install Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

3.  **Configure Environment**
    Create a `.env` file in the root directory with the following variables:
    ```env
    EMAIL_USER=your_email@gmail.com
    EMAIL_PASSWORD=your_app_password
    IMAP_SERVER=imap.gmail.com
    SMTP_SERVER=smtp.gmail.com
    GEMINI_API_KEY=your_gemini_api_key
    ALERT_RECIPIENT=alert_receiver@example.com
    DOWNLOAD_FOLDER=downloads
    ```

## 🎮 Usage

1.  **Start the Agent**
    ```bash
    python main.py
    ```

2.  **Set a Rule**
    The agent will ask for a rule in the console.
    *   *Example*: "Check for any shipments marked as 'Delayed' or stock levels below 100."

3.  **Send an Email**
    Send an email to the configured `EMAIL_USER` with an Excel file attached.

4.  **Sit Back**
    *   The agent detects the email.
    *   Downloads and checks if the file is relevant to your rule.
    *   Analyzes the data.
    *   **If a risk is found**: You receive an alert email immediately.

## 📂 Project Structure

*   `main.py`: Entry point. Handles the background thread, user input loop, and orchestrates the flow.
*   `data_analyzer.py`: Contains logic for Gemini API integration, file filtering, and data analysis.
*   `email_service.py`: Handles IMAP connections, attachment downloading, and SMTP email sending.
*   `config.py`: Loads configuration from `.env`.

## ⚠️ Requirements

*   Python 3.8+
*   A Google Cloud Project with Gemini API access.
*   An email account with IMAP enabled (App Password recommended for Gmail).
