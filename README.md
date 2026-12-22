# How to run (Windows)
1. Install Python and MySQL (XAMPP is easiest: start MySQL).
2. Import schema.sql (in phpMyAdmin: Import).
3. Rename .env.example to .env and add your API keys:
   Claude: platform.claude.com | ChatGPT: platform.openai.com
   Gemini: aistudio.google.com | DeepSeek: platform.deepseek.com
4. In this folder open a terminal:
   pip install -r requirements.txt
   python app.py
5. Open http://127.0.0.1:5000

API use is paid separately from chat subscriptions.
Always check the math before printing. This app is for your own computer; do not put it online without adding a login.
