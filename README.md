# SODI AI

دستیار شخصی فارسی‌زبان، محلی‌محور و رایگان.

## ویژگی‌ها
- مغز آفلاین با Ollama (qwen2.5:3b)
- مدل‌های ابری رایگان: Groq، Gemini، OVH، LLM7
- حالت هوشمند: مشورت دو مدل و ادغام پاسخ
- جست‌وجوی وب با منبع
- پشتیبانی SOCKS5/VPN
- رابط وب فارسی + AI Hub

## نصب
pip install -r requirements.txt
ollama pull qwen2.5:3b
python3 server.py

سپس http://127.0.0.1:8080

## کلیدها
کلیدها در ~/.sodi/NAME.key (chmod 600). بدون کلید هم OVH/LLM7/Ollama کار می‌کنند.

## لایسنس
MIT
