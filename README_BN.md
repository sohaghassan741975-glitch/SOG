# ClipGenius AI PRO (v0.1)

## ইনস্টলার (.exe) বানানো
**উপায় ১ (GitHub, নিজের PC-তে কিছু লাগবে না):** GitHub-এ একটি repository খুলে এই ফোল্ডারের সব ফাইল (`.github` সহ) আপলোড করুন → Actions → Build installer → শেষ হলে `installer` artifact ডাউনলোড করুন।

**উপায় ২ (Windows PC):** Python 3.11 ও Inno Setup 6 ইনস্টল করে `build.bat` চালান। ফল: `Output\ClipGenius_AI_PRO_Setup.exe`

## ব্যবহার
1. Open file দিন, অথবা URL দিয়ে অনুমতির বক্সে টিক দিয়ে Download করুন।
2. ভাষা ও মডেল বেছে Find clips চাপুন (প্রথমবার মডেল ডাউনলোডে ইন্টারনেট লাগবে)।
3. ক্লিপে ক্লিক করে প্রিভিউ দেখুন; Start/End বদলে Apply times চাপুন।
4. Captions, Animated, Vertical ঠিক করে Export checked চাপুন।
5. Save project / Open project দিয়ে কাজ রেখে পরে খুলুন।

আনইনস্টল: Windows Settings → Apps → ClipGenius AI PRO → Uninstall

## সীমাবদ্ধতা
- টপিক বাছাই হয় বাক্য, বিরতি ও সাধারণ স্কোর দিয়ে; আসল সেমান্টিক AI নয়।
- অনুবাদ শুধু ইংরেজিতে; ইংরেজি থেকে বাংলা নেই।
- GPU ট্রান্সক্রিপশনের CUDA লাইব্রেরি সঙ্গে নেই; না থাকলে CPU চলবে।
- প্রিভিউতে ক্যাপশন দেখায় না। ভার্টিক্যাল ক্রপ মাঝখান থেকে হয়।
- প্রজেক্ট JSON ফাইলে থাকে (SQLite নয়)।
