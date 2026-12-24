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

        note_message = (
            "🚀 <b>Ready to crack your next Himachal Govt Exam?</b>\n\n"
            "Don't just guess, test yourself! Attempt full-length mock tests, track your daily streak, "
            "and compete on the live State Leaderboard.\n\n"
            "🌐 <b><a href='https://hp-exam-pro.vercel.app'>👉 Join HP Exam Pro Now</a></b>"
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
