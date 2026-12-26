import os
import random
import asyncio
from datetime import datetime, timezone, timedelta
from supabase import create_client
from telegram import Bot

# ==================== CONFIGURATION (GitHub Secrets) ====================
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")  # ⚠️ Note: Use SERVICE_ROLE key for UPDATE
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
CHANNEL_USERNAME = os.environ.get("TELEGRAM_CHANNEL")
GROUP_USERNAME = os.environ.get("TELEGRAM_GROUP")
# ========================================================================

# Weekly Subject Rotation (IST Weekday: 0 = Monday ... 6 = Sunday)
WEEKLY_SCHEDULE = {
    0: {"label": "HP GK", "subjects": ["hp_gk"]},
    1: {"label": "Computer", "subjects": ["computer"]},
    2: {"label": "History & Polity", "subjects": ["history", "polity"]},
    3: {"label": "General Science", "subjects": ["science"]},
    4: {"label": "Hindi & English", "subjects": ["hindi", "english"]},
    5: {"label": "Geography & Economy", "subjects": ["geography", "economics"]},
    6: {"label": "Current Affairs", "subjects": ["current_affairs"]},
}

# 50 Daily Quotes (30 Kung Fu Panda characters + 20 Warriors & Philosophers)
DAILY_QUOTES = [
    # --- 30 Kung Fu Panda Quotes ---
    {"text": "Let go of what happened yesterday and stop fearing tomorrow; focus completely on the effort you can give today.", "author": "Master Oogway (Kung Fu Panda)"},
    {"text": "There is no hidden shortcut to mastery; the real magic begins the moment you believe in your own effort.", "author": "Po (Kung Fu Panda)"},
    {"text": "A calm mind sees the solution clearly, while a restless mind only creates more noise.", "author": "Master Oogway (Kung Fu Panda)"},
    {"text": "If you only practice what already feels easy, you will never discover how capable you truly are.", "author": "Master Shifu (Kung Fu Panda)"},
    {"text": "True strength is not about defeating others; it is about conquering your own doubts every single day.", "author": "Tigress (Kung Fu Panda)"},
    {"text": "You cannot control the storm around you, but you can always control the stillness within you.", "author": "Master Oogway (Kung Fu Panda)"},
    {"text": "Even the longest journey up the mountain starts with showing up for one quiet hour of practice.", "author": "Master Shifu (Kung Fu Panda)"},
    {"text": "Your past mistakes do not decide your future rank; your daily habits from today do.", "author": "Po (Kung Fu Panda)"},
    {"text": "Patience is not waiting passively; it is working steadily while trusting that the seed will grow.", "author": "Master Oogway (Kung Fu Panda)"},
    {"text": "Before you can win the exam in the hall, you must win the battle of focus inside your own mind.", "author": "Master Shifu (Kung Fu Panda)"},
    {"text": "Do not compare your beginning to someone else's finish line; walk your own path with discipline.", "author": "Po (Kung Fu Panda)"},
    {"text": "Greatness is rarely born from talent alone; it is forged through patience, humility, and daily repetition.", "author": "Master Shifu (Kung Fu Panda)"},
    {"text": "When you stop worrying about the result and immerse yourself in the process, clarity naturally follows.", "author": "Master Oogway (Kung Fu Panda)"},
    {"text": "Every master was once a beginner who refused to quit when the training got tough.", "author": "Master Shifu (Kung Fu Panda)"},
    {"text": "An anxious mind misses the simplest answers; breathe, stay grounded, and trust your preparation.", "author": "Master Oogway (Kung Fu Panda)"},
    {"text": "You do not need to be someone else to succeed; you only need to become the most disciplined version of yourself.", "author": "Po (Kung Fu Panda)"},
    {"text": "What feels like a setback today is often the exact lesson preparing you for a bigger victory tomorrow.", "author": "Master Oogway (Kung Fu Panda)"},
    {"text": "Master the fundamentals so well that pressure cannot shake your foundation.", "author": "Master Shifu (Kung Fu Panda)"},
    {"text": "Doubt fades the moment action begins; pick up the book and take the first step.", "author": "Tigress (Kung Fu Panda)"},
    {"text": "True confidence is quiet; it comes from thousands of honest hours spent when nobody was watching.", "author": "Tigress (Kung Fu Panda)"},
    {"text": "Do not rush the harvest—water your preparation daily and let time do its work.", "author": "Master Oogway (Kung Fu Panda)"},
    {"text": "A scattered mind chases ten shortcuts; a focused mind finishes one syllabus completely.", "author": "Master Shifu (Kung Fu Panda)"},
    {"text": "When you embrace hard work without complaining, you become unstoppable.", "author": "Po (Kung Fu Panda)"},
    {"text": "Inner peace does not mean avoiding challenges; it means facing them with a steady heart.", "author": "Master Oogway (Kung Fu Panda)"},
    {"text": "Small, consistent victories every morning build the confidence to face any exam paper.", "author": "Mr. Ping (Kung Fu Panda)"},
    {"text": "Let your discipline be louder than your excuses.", "author": "Tigress (Kung Fu Panda)"},
    {"text": "The mind is sharpest when it is neither chasing yesterday's regret nor tomorrow's fear.", "author": "Master Oogway (Kung Fu Panda)"},
    {"text": "Stay humble in your wins and steady in your losses—both are just teachers on the path.", "author": "Master Shifu (Kung Fu Panda)"},
    {"text": "Consistency turns ordinary effort into extraordinary mastery.", "author": "Po (Kung Fu Panda)"},
    {"text": "Believe that your daily effort matters, because every single revision brings you closer to your goal.", "author": "Mr. Ping (Kung Fu Panda)"},

    # --- 20 Classic Warrior & Philosopher Quotes ---
    {"text": "Step by step, walk the thousand-mile road.", "author": "Miyamoto Musashi"},
    {"text": "Do nothing that is of no use to your path.", "author": "Miyamoto Musashi"},
    {"text": "Today's true victory is overcoming who you were yesterday.", "author": "Miyamoto Musashi"},
    {"text": "There is more than one path to the top of the mountain; find yours and climb steadily.", "author": "Miyamoto Musashi"},
    {"text": "Train your mind to see beyond what is obvious on the surface.", "author": "Miyamoto Musashi"},
    {"text": "Victorious warriors win first in preparation, and then go to the battlefield.", "author": "Sun Tzu"},
    {"text": "In the midst of chaos, there is also opportunity.", "author": "Sun Tzu"},
    {"text": "Know yourself and know your test, and you need not fear the outcome of a hundred battles.", "author": "Sun Tzu"},
    {"text": "A journey of a thousand miles begins with a single step.", "author": "Lao Tzu"},
    {"text": "Mastering others is strength; mastering yourself is true power.", "author": "Lao Tzu"},
    {"text": "Nature does not hurry, yet everything is accomplished.", "author": "Lao Tzu"},
    {"text": "When I let go of what I am, I become what I might be.", "author": "Lao Tzu"},
    {"text": "You have power over your own mind, not over outside events; realize this and you will find strength.", "author": "Marcus Aurelius"},
    {"text": "Waste no more time arguing about what a good person should be—simply be one.", "author": "Marcus Aurelius"},
    {"text": "The obstacle in the path becomes the way forward.", "author": "Marcus Aurelius"},
    {"text": "First say to yourself what you would be, and then do what you have to do.", "author": "Epictetus"},
    {"text": "No great thing is created suddenly; it takes time and steady effort.", "author": "Epictetus"},
    {"text": "Luck is what happens when preparation meets opportunity.", "author": "Seneca"},
    {"text": "It does not matter how slowly you go, as long as you do not stop.", "author": "Confucius"},
    {"text": "Arise, awake, and stop not till the goal is reached.", "author": "Swami Vivekananda"},
]


def fetch_unposted_ids(supabase, subjects):
    """Pagination ke saath target subjects ke saare unposted direct question IDs fetch karein."""
    all_ids = []
    page_size = 1000
    start = 0

    while True:
        res = (
            supabase.table("questions")
            .select("id")
            .in_("subject", subjects)
            .eq("q_type", "direct")
            .eq("posted_to_telegram", False)
            .range(start, start + page_size - 1)
            .execute()
        )
        batch = res.data or []
        all_ids.extend(row["id"] for row in batch)
        if len(batch) < page_size:
            break
        start += page_size

    return all_ids


async def send_daily_quiz():
    if not all([SUPABASE_URL, SUPABASE_KEY, TELEGRAM_BOT_TOKEN, CHANNEL_USERNAME, GROUP_USERNAME]):
        print("❌ Error: Kuch credentials missing hain! Kripya GitHub Settings check karein.")
        return

    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

    # IST (UTC+5:30) ke hisaab se aaj ka din nikaalein
    ist_now = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    today_plan = WEEKLY_SCHEDULE[ist_now.weekday()]
    today_subjects = today_plan["subjects"]
    today_label = today_plan["label"]

    print(f"📅 Aaj ka din (IST): {ist_now.strftime('%A')} | Scheduled Topic: {today_label} ({today_subjects})")

    try:
        # 🟢 ANTI-REPEAT STEP 1: Aaj ke subject ke un-posted DIRECT sawal nikaalein
        available_ids = fetch_unposted_ids(supabase, today_subjects)

        # 🟢 ANTI-REPEAT STEP 2: Agar is subject ke saare direct sawal post ho chuke hain, toh sirf is subject ka cycle reset karein
        if not available_ids:
            print(f"🔄 {today_label} ke saare direct sawal post ho chuke hain! Cycle reset kar rahe hain...")
            (
                supabase.table("questions")
                .update({"posted_to_telegram": False})
                .in_("subject", today_subjects)
                .eq("q_type", "direct")
                .execute()
            )
            available_ids = fetch_unposted_ids(supabase, today_subjects)

        if not available_ids:
            print(f"❌ Error: {today_label} ke liye koi direct sawal nahi mila!")
            return

        print(f"📊 {today_label} mein kul {len(available_ids)} un-posted direct sawal available hain.")

        q = None
        options = []
        correct_idx = 0
        header_prefix = f"📝 {today_label} | Question of the Day:\n\n"

        # Crisp & Valid Poll dhoondhein
        random.shuffle(available_ids)
        for random_id in available_ids:
            response = supabase.table("questions").select("*").eq("id", random_id).execute()
            if not response.data:
                continue

            potential_q = response.data[0]
            q_raw = str(potential_q.get("question_text") or "").strip()

            # Telegram poll question limit (300 chars) ke andar rehne wale crisp sawal hi chunein
            if not q_raw or (len(header_prefix) + len(q_raw) > 300):
                continue

            opt1 = str(potential_q.get("opt1") or "").strip()
            opt2 = str(potential_q.get("opt2") or "").strip()
            opt3 = str(potential_q.get("opt3") or "").strip()
            opt4 = str(potential_q.get("opt4") or "").strip()

            if not all([opt1, opt2, opt3, opt4]):
                continue

            # Options 100 char limit ke andar hone chahiye
            if any(len(opt) > 100 for opt in [opt1, opt2, opt3, opt4]):
                continue

            try:
                correct_idx = int(potential_q["correct_option"]) - 1
                if correct_idx < 0 or correct_idx > 3:
                    raise ValueError
            except (ValueError, TypeError, KeyError):
                continue

            q = potential_q
            options = [opt1, opt2, opt3, opt4]
            print(f"🎯 Selected Question ID: {random_id} ({q.get('subject')})")
            break

        if not q:
            print("❌ Error: Telegram length/format rules pass karne wala koi sawal nahi mila!")
            return

        question_text = f"{header_prefix}{q['question_text'].strip()}"

        explanation = (q.get("explanation") or "").strip()
        if not explanation:
            explanation = "HP Exam Pro par apni taiyari jaari rakhein!"
        if len(explanation) > 200:
            explanation = explanation[:197] + "..."

        bot = Bot(token=TELEGRAM_BOT_TOKEN)

        # 🟢 AUTO-ROTATING DAILY QUOTE (50 din tak bina repeat hue)
        day_of_year = ist_now.timetuple().tm_yday
        today_item = DAILY_QUOTES[day_of_year % len(DAILY_QUOTES)]

        note_message = (
            f"<blockquote>💡 <i>\"{today_item['text']}\"</i>\n"
            f"— <b>{today_item['author']}</b></blockquote>\n\n"
            "🌐 <b><a href='https://hp-exam-pro.vercel.app'>👉 Practice Full Mock Tests on HP Exam Pro</a></b>"
        )

        posted_any = False

        # 🟢 ENGINE 1: MAIN GROUP
        print("🚀 Main Group par Non-Anonymous quiz bhej rahe hain...")
        try:
            await bot.send_poll(
                chat_id=GROUP_USERNAME,
                question=question_text,
                options=options,
                is_anonymous=False,
                type="quiz",
                correct_option_id=correct_idx,
                explanation=explanation,
            )
            await bot.send_message(
                chat_id=GROUP_USERNAME,
                text=note_message,
                parse_mode="HTML",
                disable_web_page_preview=False,
            )
            posted_any = True
        except Exception as e:
            print(f"⚠️ Group mein error: {e}")

        # 🟢 ENGINE 2: CHANNEL
        print("🚀 Channel par Anonymous quiz bhej rahe hain...")
        try:
            await bot.send_poll(
                chat_id=CHANNEL_USERNAME,
                question=question_text,
                options=options,
                is_anonymous=True,
                type="quiz",
                correct_option_id=correct_idx,
                explanation=explanation,
            )
            await bot.send_message(
                chat_id=CHANNEL_USERNAME,
                text=note_message,
                parse_mode="HTML",
                disable_web_page_preview=False,
            )
            posted_any = True
        except Exception as e:
            print(f"⚠️ Channel mein error: {e}")

        # 🟢 ANTI-REPEAT STEP 3: Database mein True mark karein aur verify karein
        if posted_any:
            update_res = (
                supabase.table("questions")
                .update({"posted_to_telegram": True})
                .eq("id", q["id"])
                .execute()
            )
            if update_res.data:
                print(f"✅ Question ID #{q['id']} ko Telegram Posted mark kar diya gaya hai!")
            else:
                print(
                    f"⚠️ WARNING: Question ID #{q['id']} update nahi hua! "
                    "GitHub Secrets mein SUPABASE_KEY ki jagah 'service_role' key use karein (RLS block kar raha hai)."
                )

    except Exception as e:
        print(f"❌ Bada error aaya: {e}")


if __name__ == "__main__":
    asyncio.run(send_daily_quiz())
