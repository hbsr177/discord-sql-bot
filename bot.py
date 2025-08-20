import discord
from discord.ext import commands
from discord.ui import View, Button
import sqlite3
from tabulate import tabulate  
import asyncio
from dotenv import load_dotenv
import os



# 🔒 Global DB lock to prevent "database is locked" errors
db_lock = asyncio.Lock()

# 🔑 Your bot token
load_dotenv()
TOKEN= os.getenv("TOKEN")
announcement_channel_id = int(os.getenv("ANNOUNCEMENT_CHANNEL_ID"))
sql_challenge_channel_id = int(os.getenv("SQL_CHALLENGE_CHANNEL_ID"))
ADMIN_USER_ID = int(os.getenv("ADMIN_USER_ID"))

# ✅ Enable Discord intents
intents = discord.Intents.default()
intents.messages = True  # Ensure this is enabled
intents.guilds = True
intents.message_content = True  # VERY IMPORTANT
intents.dm_messages = True

bot = commands.Bot(command_prefix="!", intents=intents, help_command=None, case_insensitive=True)

announcement_channel_id = sql_challenge_channel_id  # Replace with your actual announcement channel ID

# Store active questions for each user
active_questions = {}  # Key = user_id, Value = {"question": ..., "correct_answer": ...}

# ✅ Connect to SQLite Database
def get_db_connection():
    return sqlite3.connect("indian_sql_game.db")

@bot.event
async def on_ready():
    print(f"✅ Bot is online as {bot.user}")
    print("📌 Registered Commands:")
    for command in bot.commands:
        print(f"- {command.name}")

# 🎯 1️⃣ Define Button View
class StartChallengeView(View):
    def __init__(self):
        super().__init__()
        self.add_item(Button(label="Start SQL Challenge", style=discord.ButtonStyle.green, custom_id="start_sql_challenge"))

# 🎯 2️⃣ Handle Button Click (Send SQL Challenge in DM)
@bot.event
async def on_interaction(interaction: discord.Interaction):
    """Handles the button click event and sends SQL Challenge instructions in DM."""
    if interaction.data["custom_id"] == "start_sql_challenge":
        user = interaction.user
        await interaction.response.send_message(f"✅ {user.mention}, check your DMs for the SQL challenge instructions!", ephemeral=True)

        try:
            await user.send(
                "👋 **Welcome to the SQL Challenge!** 🚀\n\n"
                "Here's everything you need to know to get started:\n\n"
                "🧠 **Commands You Can Use:**\n"
                "- `!sql` → Start a new SQL question\n"
                "- `!sql <difficulty> <topic>` → Start with a specific difficulty and topic\n"
                "- `!answer <SQL query>` → Submit your answer\n"
                "- `!quit` → Quit the current challenge and view the correct answer\n"
                "- `!profile` → See your points and progress\n"
                "- `!leaderboard` → View the weekly top scorers\n\n"
                "💡 **Difficulty Levels** (case-sensitive): `easy`, `medium`, `hard`\n"
                "📚 **Available Topics** (case-sensitive): `SELECT`, `JOINS`, `AGGREGATES`, `CASE_WHEN`, `SUBQUERY`, `CTE`, `WINDOW_FUNCTIONS`\n\n"
                "🎯 **Daily Limit:**\n"
                "- You can solve up to **10 SQL questions per day** (including daily challenges)\n\n"
                "🏆 **Point System:**\n"
                "- `Easy` → 1 point\n"
                "- `Medium` → 2 points\n"
                "- `Hard` → 3 points\n"
                "- 🔥 **Bonus**: Every 4-day answer streak gives bonus points!\n\n"
                "📈 **Adaptive Difficulty:**\n"
                "- 3 correct answers in a row? → You move up!\n"
                "- 2 wrong answers in a row? → You go down.\n\n"
                "📅 **Daily Reminders Enabled:**\n"
                "- You'll now receive a **Daily SQL Challenge at 10 PM IST** via DM.\n"
                "You can opt out anytime using `!disable_reminders`.\n\n"
                "💬 **How to Answer**\n"
                "When you get a question, reply in DM using:\n"
                "```!answer SELECT * FROM employees WHERE department = 'Sales';```\n"
                "Make sure your query is inside the same line as `!answer`. Don't press Enter between them!\n\n"
                "Ready? Type `!sql` in DM now to begin your first challenge. Let’s go! 💪"
            )

        except discord.Forbidden:
            print("❌ DM FAILED: User has DMs disabled!")
            await interaction.response.send_message("❌ I couldn't send you a DM. Please enable DMs for this server.", ephemeral=True)
            return

        # ✅ Add to reminders
        conn = sqlite3.connect("indian_sql_game.db")
        cursor = conn.cursor()
        cursor.execute("INSERT OR IGNORE INTO reminders (user_id) VALUES (?)", (user.id,))
        conn.commit()
        conn.close()
        
        print(f"✅ {user.name} (ID: {user.id}) has been added to daily reminders.")

        # ✅ Announce in public channel
        announcement_channel = bot.get_channel(announcement_channel_id)
        if announcement_channel:
            await announcement_channel.send(f"🎉 {user.mention} just started their **first SQL Challenge**! Wish them luck! 🚀")

# 📌 3️⃣ Command to Setup the Button in a Channel
@bot.command()
async def setupchallenge(ctx):
    """Send an embed message with a 'Start Challenge' button"""
    print(f"🔍 setupchallenge command triggered by {ctx.author}")  # Debug log in the terminal

    embed = discord.Embed(
        title="🚀 SQL Challenge",
        description="Click the button below to start a **SQL Challenge** and receive a question in your **DMs**!",
        color=discord.Color.blue()
    )
    embed.set_footer(text="Solve SQL questions, earn points, and climb the leaderboard!")

    view = StartChallengeView()

    try:
        await ctx.send(embed=embed, view=view)
        print("✅ Embed message sent successfully!")  # Debug log when message is sent
    except Exception as e:
        print(f"❌ Error: {e}")  # Print any errors


import sqlite3
import discord
from discord.ext import commands
from tabulate import tabulate

# ✅ Global dictionary to track active questions
active_questions = {}

import json

from datetime import datetime

@bot.command()
async def sql(ctx, difficulty=None, topic=None):
    if ctx.guild:
        await ctx.message.delete()
        await ctx.author.send("⚠️ **Use `!sql` in DMs only!**")
        return

    user = ctx.author

    if user.id in active_questions:
        await user.send("⚠️ **You already have an active challenge!**\nUse `!answer <query>` or `!quit` to proceed.")
        return

    async with db_lock:
        conn = sqlite3.connect("indian_sql_game.db")
        cursor = conn.cursor()

        today_str = datetime.today().strftime("%Y-%m-%d")
        cursor.execute("""
            SELECT difficulty, correct_streak, incorrect_streak, last_answer_date, questions_solved_today
            FROM user_progress WHERE user_id = ?
        """, (user.id,))
        progress = cursor.fetchone()

        if progress:
            user_difficulty, correct_streak, incorrect_streak, last_date, solved_today = progress
            if last_date != today_str:
                solved_today = 0
        else:
            user_difficulty = "easy"
            correct_streak = 0
            incorrect_streak = 0
            last_date = today_str
            solved_today = 0
            cursor.execute("""
                INSERT INTO user_progress (user_id, difficulty, correct_streak, incorrect_streak, last_answer_date, questions_solved_today)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (user.id, user_difficulty, correct_streak, incorrect_streak, last_date, solved_today))
            conn.commit()

        if solved_today >= 10:
            await user.send("⛔ **Daily Limit Reached!** You can only solve 10 questions per day. Try again tomorrow! 😊")
            conn.close()
            return

        valid_difficulties = ["easy", "medium", "hard"]
        valid_topics = ["SELECT", "JOINS", "AGGREGATES", "CASE_WHEN", "SUBQUERY", "CTE", "WINDOW_FUNCTIONS"]

        if difficulty:
            difficulty = difficulty.lower()
            if difficulty not in valid_difficulties:
                await user.send("⚠️ Invalid difficulty! Choose from: `easy`, `medium`, `hard`.")
                conn.close()
                return
            user_difficulty = difficulty
        else:
            difficulty = user_difficulty

        if topic:
            topic = topic.upper()
            if topic not in valid_topics:
                await user.send("⚠️ Invalid topic! Choose from: `SELECT`, `JOINS`, `AGGREGATES`, `CASE_WHEN`, `SUBQUERY`, `CTE`, `WINDOW_FUNCTIONS`.")
                conn.close()
                return

        time_limit = {"easy": 10, "medium": 15, "hard": 20}.get(difficulty, 20)

        # ✅ Check if any unseen questions exist
        if topic:
            cursor.execute("""
                SELECT COUNT(*) FROM questions
                WHERE difficulty = ? AND topic = ? AND id NOT IN (
                    SELECT question_id FROM question_history WHERE user_id = ?
                )
            """, (difficulty, topic, user.id))
        else:
            cursor.execute("""
                SELECT COUNT(*) FROM questions
                WHERE difficulty = ? AND id NOT IN (
                    SELECT question_id FROM question_history WHERE user_id = ?
                )
            """, (difficulty, user.id))

        unseen_count = cursor.fetchone()[0]
        if unseen_count == 0:
            await user.send("🎉 You've completed all questions for this difficulty" +
                            (f" and topic `{topic}`!" if topic else "!") +
                            "\n\nWould you like to **restart** and try them again?\n"
                            "Reply with `!redo` to reset your question history and continue, or `!skipredo` to finish.")
            conn.close()
            return

        # ✅ Fetch an unseen question
        if topic:
            cursor.execute("""
                SELECT id, question, correct_answer, related_tables 
                FROM questions 
                WHERE difficulty = ? AND topic = ?
                  AND id NOT IN (
                      SELECT question_id FROM question_history WHERE user_id = ?
                  )
                ORDER BY RANDOM() LIMIT 1
            """, (difficulty, topic, user.id))
        else:
            cursor.execute("""
                SELECT id, question, correct_answer, related_tables 
                FROM questions 
                WHERE difficulty = ?
                  AND id NOT IN (
                      SELECT question_id FROM question_history WHERE user_id = ?
                  )
                ORDER BY RANDOM() LIMIT 1
            """, (difficulty, user.id))

        question_data = cursor.fetchone()

        if not question_data:
            await user.send("⚠️ Something went wrong fetching your question. Please try again.")
            conn.close()
            return

        question_id, question_text, correct_answer, related_tables = question_data

        # ✅ Track question as active
        active_questions[user.id] = {
            "question": question_text,
            "correct_answer": correct_answer,
            "difficulty": difficulty,
            "question_id": question_id
        }

        # ✅ Track history
        cursor.execute("INSERT OR IGNORE INTO question_history (user_id, question_id) VALUES (?, ?)", (user.id, question_id))
        conn.commit()

        try:
            await user.send(f"📜 **SQL Challenge ({difficulty.upper()} - {topic.upper() if topic else 'RANDOM'})**\n\n{question_text}")
            await user.send("💡 **Relevant tables for this question:**")

            for table in related_tables.split(","):
                table = table.strip()
                try:
                    cursor.execute(f"SELECT * FROM {table} LIMIT 10")
                    rows = cursor.fetchall()
                    col_names = [desc[0] for desc in cursor.description]

                    if rows:
                        table_data = tabulate(rows, headers=col_names, tablefmt="grid")
                        if len(table_data) > 1900:
                            chunks = [table_data[i:i + 1900] for i in range(0, len(table_data), 1900)]
                            for i, chunk in enumerate(chunks, start=1):
                                await user.send(f"**{table.capitalize()} Table (Part {i}):**\n```{chunk}```")
                        else:
                            await user.send(f"**{table.capitalize()} Table:**\n```{table_data}```")
                    else:
                        await user.send(f"⚠️ No data found in `{table}` table.")
                except Exception as e:
                    await user.send(f"⚠️ Error fetching `{table}` table: {e}")

            # ✅ Preview Output
            try:
                cursor.execute(correct_answer)
                result_rows = cursor.fetchall()
                result_cols = [desc[0] for desc in cursor.description]

                if result_rows:
                    output_preview = tabulate(result_rows[:10], headers=result_cols, tablefmt="grid")
                    if len(output_preview) > 1900:
                        chunks = [output_preview[i:i + 1900] for i in range(0, len(output_preview), 1900)]
                        await user.send("📤 **Expected Output Preview (First 10 rows):**")
                        for chunk in chunks:
                            await user.send(f"```{chunk}```")
                    else:
                        await user.send("📤 **Expected Output Preview (First 10 rows):**")
                        await user.send(f"```{output_preview}```")
                else:
                    await user.send("📤 **Expected Output Preview:** (No rows returned)")
            except Exception as e:
                await user.send(f"⚠️ Couldn't fetch expected output preview: {e}")

            await user.send(f"🕒 **You have {time_limit} minutes to answer!** Use `!answer <query>` to submit your answer.")

            updated_count = solved_today + 1
            cursor.execute("""
                UPDATE user_progress
                SET last_answer_date = ?, questions_solved_today = ?
                WHERE user_id = ?
            """, (today_str, updated_count, user.id))
            conn.commit()

            if updated_count in [10, 25]:
                announcement_channel = bot.get_channel(announcement_channel_id)
                if announcement_channel:
                    await announcement_channel.send(f"🏅 {user.mention} just completed **{updated_count} SQL questions today!** 🎉 Keep it going! 💪")

        except discord.Forbidden:
            await ctx.send("❌ I couldn't send you a DM. Please enable DMs for this server.")
        finally:
            conn.close()

import difflib

@bot.command()
async def answer(ctx, *, user_query):
    user = ctx.author
    sql_challenge_channel = bot.get_channel(sql_challenge_channel_id)

    if user.id not in active_questions:
        await user.send("⚠️ No active question found. Start one using `!sql`.")
        return

    challenge = active_questions[user.id]
    correct_query = challenge["correct_answer"]
    difficulty = challenge["difficulty"]
    question_text = challenge["question"]

    async with db_lock:
        conn = sqlite3.connect("indian_sql_game.db")
        cursor = conn.cursor()

        try:
            # Get the question_id from DB
            cursor.execute("SELECT id FROM questions WHERE question = ?", (question_text,))
            question_id_row = cursor.fetchone()
            if not question_id_row:
                await user.send("⚠️ Could not find question in the database.")
                conn.close()
                return
            question_id = question_id_row[0]

            # Run correct & user query
            cursor.execute(correct_query)
            correct_result = cursor.fetchall()

            cursor.execute(user_query)
            user_result = cursor.fetchall()
            user_cols = [desc[0] for desc in cursor.description]

            # Fetch progress
            cursor.execute("SELECT difficulty, correct_streak, incorrect_streak, last_answer_date, streak_days FROM user_progress WHERE user_id = ?", (user.id,))
            progress = cursor.fetchone()
            current_difficulty, correct_streak, incorrect_streak, last_answer_date, streak_days = progress if progress else ("easy", 0, 0, None, 0)

            from datetime import datetime, timedelta
            today = datetime.today().date()

            if user_result == correct_result:
                correct_streak += 1
                incorrect_streak = 0

                if last_answer_date:
                    last_date = datetime.strptime(last_answer_date, "%Y-%m-%d").date()
                    streak_days = streak_days + 1 if (today - last_date).days == 1 else 1
                else:
                    streak_days = 1

                # Bonus logic
                bonus_points = 5 + ((streak_days // 4 - 1) * 2) if streak_days >= 4 and streak_days % 4 == 0 else 0
                progress_message = ""

                if correct_streak == 3 and difficulty in ["easy", "medium"]:
                    new_difficulty = {"easy": "medium", "medium": "hard"}[difficulty]
                    progress_message = f"\n🚀 **You've mastered {difficulty.upper()}!** Moving to **{new_difficulty.upper()}**."
                    difficulty = new_difficulty
                    correct_streak = 0

                # Insert score and user if not exists
                cursor.execute("INSERT OR IGNORE INTO players (user_id, name) VALUES (?, ?)", (user.id, user.name))
                cursor.execute("INSERT OR IGNORE INTO scores (user_id, overall_points, weekly_points) VALUES (?, 0, 0)", (user.id,))
                points_map = {"easy": 1, "medium": 2, "hard": 3}
                total_points = points_map[difficulty] + bonus_points
                cursor.execute("UPDATE scores SET overall_points = overall_points + ?, weekly_points = weekly_points + ? WHERE user_id = ?", (total_points, total_points, user.id))

                # ✅ Track this question as answered
                cursor.execute("INSERT INTO question_history (user_id, question_id) VALUES (?, ?)", (user.id, question_id))

                # ✅ Delete from active questions
                del active_questions[user.id]

                # ✅ Send success message
                msg = f"✅ **Correct!** You earned **{points_map[difficulty]} points!**{progress_message}"
                if streak_days > 1:
                    msg += f"\n🔥 You're on a {streak_days}-day streak!"
                if bonus_points > 0:
                    msg += f"\n🎁 Bonus: +{bonus_points} points!"
                await user.send(msg)

                # ✅ Show output table
                if user_result:
                    output_table = tabulate(user_result[:10], headers=user_cols, tablefmt="grid")
                    if len(output_table) > 1900:
                        chunks = [output_table[i:i + 1900] for i in range(0, len(output_table), 1900)]
                        await user.send("📤 **Your Output Preview (First 10 rows):**")
                        for i, chunk in enumerate(chunks, 1):
                            await user.send(f"```{chunk}```")
                    else:
                        await user.send("📤 **Your Output Preview (First 10 rows):**")
                        await user.send(f"```{output_table}```")
                else:
                    await user.send("📤 **Your Output Preview:** (No rows returned)")

                if sql_challenge_channel:
                    await sql_challenge_channel.send(
                        f"🎯 **{ctx.author.name}** solved a {difficulty.upper()} SQL challenge and earned {total_points} points!"
                    )

            else:
                correct_streak = 0
                incorrect_streak += 1
                streak_days = 0

                if incorrect_streak == 2 and difficulty in ["medium", "hard"]:
                    new_difficulty = {"medium": "easy", "hard": "medium"}[difficulty]
                    difficulty = new_difficulty
                    incorrect_streak = 0

                correct_str = "\n".join([str(row) for row in correct_result[:3]]) or "(No results)"
                user_str = "\n".join([str(row) for row in user_result[:3]]) or "(No results)"
                await user.send(f"❌ **Incorrect Answer!** Try again.\n\nExpected:\n```{correct_str}```\nYour Output:\n```{user_str}```")

            # ✅ Update user progress (skip if daily challenge)
            if difficulty != "daily":
                cursor.execute("""
                    INSERT OR IGNORE INTO user_progress (user_id, difficulty, correct_streak, incorrect_streak, last_answer_date, streak_days) 
                    VALUES (?, ?, 0, 0, ?, 0)
                """, (user.id, difficulty, today.strftime("%Y-%m-%d")))
                cursor.execute("""
                    UPDATE user_progress 
                    SET difficulty = ?, correct_streak = ?, incorrect_streak = ?, last_answer_date = ?, streak_days = ?
                    WHERE user_id = ?
                """, (difficulty, correct_streak, incorrect_streak, today.strftime("%Y-%m-%d"), streak_days, user.id))

            conn.commit()

            # ✅ Completion Check
            cursor.execute("SELECT COUNT(*) FROM questions")
            total_questions = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM question_history WHERE user_id = ?", (user.id,))
            solved_questions = cursor.fetchone()[0]

            if solved_questions >= total_questions:
                await user.send("🎉 **You've completed all available questions!**\nType `!resetquestions` to start over or come back later when new questions are added.")

        except sqlite3.Error as e:
            await user.send(f"⚠️ SQL Error: {e}")
        finally:
            conn.close()

@answer.error
async def answer_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("⚠️ You forgot to include your SQL query!\nUse `!answer <your SQL query>`.")

@bot.event
async def on_message(message):
    """Restrict commands in `#sql-challenge` and enforce DM-only for `!sql`."""
    if message.author == bot.user:
        return  # Ignore bot messages

    channel = message.channel
    user = message.author

    # ✅ Check if message is in `#sql-challenge`
    sql_challenge_channel_id = sql_challenge_channel_id  # Replace with the actual ID
    allowed_commands = ["!profile", "!leaderboard", "!sqlhelp", "!setupchallenge"]

    if channel.id == sql_challenge_channel_id:
        # ❌ If `!sql` is used in `#sql-challenge`, delete and notify in DM
        if message.content.startswith("!sql"):
            await message.delete()
            await user.send("⚠️ **Use `!sql` in DMs only!**\nYour message was deleted from `#sql-challenge`.")
            return

        # ❌ If other unauthorized commands are used, delete and notify
        if not any(message.content.startswith(cmd) for cmd in allowed_commands):
            await message.delete()
            await user.send("⚠️ **Only `!profile`, `!leaderboard`, and `!sqlhelp` are allowed in `#sql-challenge`.**")
            return

    await bot.process_commands(message)  # Process other commands normally

@bot.command()
async def profile(ctx):
    """Show the user's profile with points."""
    user = ctx.author

    async with db_lock:
        conn = sqlite3.connect("indian_sql_game.db")
        cursor = conn.cursor()

        # ✅ Ensure user exists in `players` table
        cursor.execute("INSERT OR IGNORE INTO players (user_id, name) VALUES (?, ?)", (user.id, user.name))

        # ✅ Ensure user exists in `scores` table
        cursor.execute("INSERT OR IGNORE INTO scores (user_id, overall_points, weekly_points) VALUES (?, 0, 0)", (user.id,))

        conn.commit()  # Save changes

        # ✅ Fetch User's Name and Points
        cursor.execute("""
            SELECT players.name, scores.overall_points, scores.weekly_points
            FROM players 
            LEFT JOIN scores ON players.user_id = scores.user_id
            WHERE players.user_id = ?
        """, (user.id,))
        
        result = cursor.fetchone()
        conn.close()

    # ✅ Send result (outside the lock)
    if result:
        name, overall_points, weekly_points = result
        await ctx.send(f"📊 **Your Profile:**\n👤 Name: {name}\n🏆 Overall Points: {overall_points}\n📅 Weekly Points: {weekly_points}")
    else:
        await ctx.send("❌ You haven't played yet! Use `!sql` to start a challenge.")

import datetime

@bot.command()
async def leaderboard(ctx):
    """Show the top 10 users based on weekly points and display the current week number."""

    async with db_lock:
        conn = sqlite3.connect("indian_sql_game.db")
        cursor = conn.cursor()

        # ✅ Get current week number
        from datetime import datetime 
        current_week = datetime.today().isocalendar()[1]

        # ✅ Fetch Top 10 Users with Weekly & Overall Scores
        cursor.execute("""
            SELECT players.name, scores.weekly_points, scores.overall_points
            FROM players
            JOIN scores ON players.user_id = scores.user_id
            ORDER BY scores.weekly_points DESC
            LIMIT 10
        """)
        results = cursor.fetchall()
        conn.close()

    if results:
        leaderboard_text = f"🏆 **Weekly Leaderboard - Week {current_week}** 🏆\n"
        for i, (name, weekly_points, overall_points) in enumerate(results, start=1):
            leaderboard_text += f"{i}. {name} - {weekly_points} points (**Overall: {overall_points}**)\n"
        await ctx.send(leaderboard_text)
    else:
        await ctx.send(f"📉 **Weekly Leaderboard - Week {current_week}**\nNo users have scored points yet. Be the first to play!")

@bot.command()
async def quit(ctx):
    """Allows a user to quit their current challenge and see the correct answer."""
    
    user_id = ctx.author.id

    # ✅ Check if the user has an active challenge
    if user_id not in active_questions:
        await ctx.send(f"⚠️ {ctx.author.mention}, you don't have an active challenge to quit!")
        return

    challenge = active_questions[user_id]
    correct_answer = challenge["correct_answer"]

    # ✅ Remove challenge
    del active_questions[user_id]

    # ✅ Send correct answer
    await ctx.send(f"🚪 {ctx.author.mention}, you quit the challenge.\n"
                   f"📖 The correct answer was:\n```sql\n{correct_answer}\n```\n"
                   f"Use `!sql` to try another question!")
import asyncio
import datetime

from datetime import datetime, timedelta  # Ensure correct imports

async def reset_weekly_points():
    """Reset the leaderboard every Monday at 10 AM."""
    while True:
        now = datetime.now()

        # Calculate next Monday 10:00 AM
        days_ahead = (7 - now.weekday()) % 7
        next_reset = now + timedelta(days=days_ahead)
        next_reset = next_reset.replace(hour=10, minute=0, second=0, microsecond=0)

        wait_time = (next_reset - now).total_seconds()
        print(f"🕒 Waiting {(wait_time / 3600):.2f} hours for next leaderboard reset...")
        await asyncio.sleep(wait_time)

        async with db_lock:
            conn = sqlite3.connect("indian_sql_game.db")
            cursor = conn.cursor()
            cursor.execute("UPDATE scores SET weekly_points = 0")
            conn.commit()
            conn.close()

        print("✅ Weekly leaderboard reset.")

        # Wait 60 seconds before looping again (prevents double execution)
        await asyncio.sleep(60)


import sqlite3

def setup_database():
    """Creates necessary tables if they don't exist."""
    conn = sqlite3.connect("indian_sql_game.db")
    cursor = conn.cursor()

    # ✅ Create `user_progress` table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS user_progress (
        user_id INTEGER PRIMARY KEY,
        difficulty TEXT DEFAULT 'easy',
        correct_streak INTEGER DEFAULT 0,
        incorrect_streak INTEGER DEFAULT 0
    )
    """)

    # ✅ Create `scores` table (if it doesn't exist)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS scores (
        user_id INTEGER PRIMARY KEY,
        overall_points INTEGER DEFAULT 0,
        weekly_points INTEGER DEFAULT 0
    )
    """)

    conn.commit()
    conn.close()
    print("✅ Database tables ensured.")

@bot.command()
async def enable_reminders(ctx):
    """Allow users to receive a daily SQL question reminder at 2 AM."""
    user = ctx.author

    conn = sqlite3.connect("indian_sql_game.db")
    cursor = conn.cursor()

    # ✅ Insert user if they haven't enabled reminders
    cursor.execute("INSERT OR IGNORE INTO reminders (user_id) VALUES (?)", (user.id,))
    conn.commit()
    conn.close()

    await user.send("✅ **You have enabled daily SQL reminders!** You will receive a question at **2 AM** every day.")

@bot.command()
async def disable_reminders(ctx):
    """Allow users to opt-out of the daily SQL reminders."""
    user = ctx.author

    conn = sqlite3.connect("indian_sql_game.db")
    cursor = conn.cursor()

    # ✅ Remove user from the reminders table
    cursor.execute("DELETE FROM reminders WHERE user_id = ?", (user.id,))
    conn.commit()
    conn.close()

    await user.send("❌ **You have disabled daily SQL reminders.** You will no longer receive a question at 2 AM.")

import asyncio
import sqlite3
import pytz
from datetime import datetime, timedelta

IST = pytz.timezone("Asia/Kolkata")  # ✅ Define IST Timezone

async def send_daily_question():
    await bot.wait_until_ready()

    while not bot.is_closed():
        now_utc = datetime.utcnow().replace(tzinfo=pytz.utc)
        now_ist = now_utc.astimezone(IST)

        next_run = now_ist.replace(hour=19, minute=0, second=0, microsecond=0)
        if now_ist > next_run:
            next_run += timedelta(days=1)

        wait_time = (next_run - now_ist).total_seconds()
        print(f"🕒 Waiting {wait_time / 3600:.2f} hours until 10 PM IST...")

        await asyncio.sleep(wait_time)

        print("📬 Starting daily SQL question task...")

        async with db_lock:
            conn = sqlite3.connect("indian_sql_game.db")
            cursor = conn.cursor()

            cursor.execute("SELECT user_id FROM reminders")
            users = cursor.fetchall()
            print(f"✅ Found {len(users)} users for reminders.")

            all_user_data = []
            for (user_id,) in users:
                cursor.execute("""
                    SELECT id, question, correct_answer, related_tables 
                    FROM questions 
                    WHERE id NOT IN (
                        SELECT question_id FROM question_history WHERE user_id = ?
                    ) 
                    ORDER BY RANDOM() LIMIT 1
                """, (user_id,))
                question_data = cursor.fetchone()

                if not question_data:
                    all_user_data.append((user_id, None, None, None, None))
                    continue

                question_id, question_text, correct_answer, related_tables = question_data

                cursor.execute("""
                    INSERT OR IGNORE INTO question_history (user_id, question_id)
                    VALUES (?, ?)
                """, (user_id, question_id))
                conn.commit()

                all_user_data.append((user_id, question_text, correct_answer, related_tables))

            conn.close()

        # ✅ Now send DMs outside the lock
        for user_id, question_text, correct_answer, related_tables in all_user_data:
            user = None
            try:
                user = await bot.fetch_user(user_id)
            except Exception as e:
                print(f"❌ Could not fetch user {user_id}: {e}")
                continue

            if not question_text:
                try:
                    await user.send("🎉 You've completed all available questions! We'll share new challenges soon.")
                except Exception as e:
                    print(f"❌ Couldn't DM user {user_id}: {e}")
                continue

            # ✅ Related table previews
            table_chunks = []
            async with db_lock:
                conn = sqlite3.connect("indian_sql_game.db")
                cursor = conn.cursor()
                for table in related_tables.split(","):
                    table = table.strip()
                    try:
                        cursor.execute(f"SELECT * FROM {table} LIMIT 5")
                        rows = cursor.fetchall()
                        col_names = [desc[0] for desc in cursor.description]

                        if rows:
                            table_data = tabulate(rows, headers=col_names, tablefmt="grid")
                            if len(table_data) > 1900:
                                chunks = [table_data[i:i + 1900] for i in range(0, len(table_data), 1900)]
                                for i, chunk in enumerate(chunks, 1):
                                    table_chunks.append(f"📊 **{table.capitalize()} Table (Part {i}):**\n```{chunk}```")
                            else:
                                table_chunks.append(f"📊 **{table.capitalize()} Table:**\n```{table_data}```")
                        else:
                            table_chunks.append(f"⚠️ **No data found in `{table}` table.**")
                    except sqlite3.Error as e:
                        table_chunks.append(f"⚠️ **Error fetching `{table}`: {e}**")
                conn.close()

            # ✅ Output preview
            output_preview_chunks = []
            async with db_lock:
                conn = sqlite3.connect("indian_sql_game.db")
                cursor = conn.cursor()
                try:
                    cursor.execute(correct_answer)
                    result = cursor.fetchall()
                    col_names = [desc[0] for desc in cursor.description]

                    if result:
                        preview_data = tabulate(result[:10], headers=col_names, tablefmt="grid")
                        if len(preview_data) > 1900:
                            chunks = [preview_data[i:i+1900] for i in range(0, len(preview_data), 1900)]
                            for chunk in chunks:
                                output_preview_chunks.append(f"🔍 **Expected Output Preview:**\n```{chunk}```")
                        else:
                            output_preview_chunks.append(f"🔍 **Expected Output Preview:**\n```{preview_data}```")
                    else:
                        output_preview_chunks.append("🔍 **Expected Output Preview:** (No rows returned)")
                except sqlite3.Error as e:
                    print(f"[❌ Daily Output Error] {e}")
                    output_preview_chunks.append(f"⚠️ **Could not generate output preview due to error: {e}**")
                conn.close()

            # ✅ Store active question
            active_questions[user_id] = {
                "question": question_text,
                "correct_answer": correct_answer,
                "difficulty": "daily"
            }

            try:
                await user.send(f"📢 **Daily SQL Challenge!** 🎯\n\n📜 **Question:** {question_text}\n💡 **Relevant Tables:** {related_tables}")
                for chunk in table_chunks:
                    await user.send(chunk)
                for chunk in output_preview_chunks:
                    await user.send(chunk)
                await user.send("⏳ Use `!answer <query>` to submit your response.")
                print(f"✅ Sent daily question to {user.name} (ID: {user.id})")
            except Exception as e:
                print(f"❌ Failed to send DM to {user_id}: {e}")

        print("✅ Daily SQL questions sent to all users.")
        await asyncio.sleep(86400)

# ✅ Start the background task when the bot is ready
@bot.event
async def on_ready():
    print(f"✅ Bot is online as {bot.user}")
    bot.loop.create_task(send_daily_question())  # Start daily reminder task


@bot.event
async def on_ready():
    print(f"✅ Bot is online as {bot.user}")
    
    # ✅ Create tables if missing
    setup_database()

    print("📌 Database setup complete.")

# ✅ Start the task when bot is ready

@bot.event
async def on_ready():
    print(f"✅ Bot is online as {bot.user}")
    setup_database()
    bot.loop.create_task(reset_weekly_points())  # if used
    bot.loop.create_task(send_daily_question())  # if used
    bot.loop.create_task(post_daily_leaderboard())  # ← Add this line

import csv
import os
import sqlite3
import discord
from discord.ext import commands

# ✅ Replace this with your Discord User ID
ADMIN_USER_ID = ADMIN_USER_ID  # ⚠️ Change this to your actual Discord user ID

import csv
import os
import sqlite3
import discord
from discord.ext import commands

# ✅ Replace with your actual Discord User ID
ADMIN_USER_ID = ADMIN_USER_ID  # Replace this with your Discord ID

@bot.command()
async def addquestion(ctx, *, content):
    """
    Admin-only command to add a SQL question.
    Format: !addquestion <topic> <difficulty> <question> | <correct_answer> | <related_tables>
    Example:
    !addquestion SUBQUERY hard Find the second-highest salary from employees | SELECT salary FROM employees ORDER BY salary DESC LIMIT 1 OFFSET 1; | employees
    """
    # ✅ Only allow the admin to run this
    if ctx.author.id != ADMIN_USER_ID:  # Replace with your actual Discord ID
        await ctx.send("❌ You are not authorized to use this command.")
        return

    try:
        # ✅ Split message into parts
        parts = content.split("|")
        if len(parts) != 3:
            await ctx.send("⚠️ Incorrect format. Please use:\n`!addquestion <topic> <difficulty> <question> | <correct_answer> | <related_tables>`")
            return

        # ✅ Extract topic, difficulty, and question from the first part
        first_part = parts[0].strip().split()
        if len(first_part) < 3:
            await ctx.send("⚠️ Please provide topic, difficulty, and question text.")
            return

        topic = first_part[0].upper()
        difficulty = first_part[1].lower()
        question_text = " ".join(first_part[2:]).strip()
        correct_answer = parts[1].strip()
        related_tables = parts[2].strip()

        # ✅ Validate difficulty
        if difficulty not in ["easy", "medium", "hard"]:
            await ctx.send("⚠️ Difficulty must be `easy`, `medium`, or `hard`.")
            return

        # ✅ Check that all related tables exist
        conn = sqlite3.connect("indian_sql_game.db")
        cursor = conn.cursor()

        # Get all existing table names
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        existing_tables = {row[0] for row in cursor.fetchall()}

        # Validate each related table
        invalid_tables = []
        for table in related_tables.split(","):
            table = table.strip()
            if table not in existing_tables:
                invalid_tables.append(table)

        if invalid_tables:
            await ctx.send(f"❌ The following table(s) do not exist in the database: {', '.join(invalid_tables)}")
            return

        # ✅ Insert the question
        cursor.execute("""
            INSERT INTO questions (topic, difficulty, question, correct_answer, related_tables)
            VALUES (?, ?, ?, ?, ?)
        """, (topic, difficulty, question_text, correct_answer, related_tables))
        conn.commit()
        conn.close()

        await ctx.send("✅ Question added successfully!")

    except Exception as e:
        await ctx.send(f"❌ An error occurred: {e}")

async def post_daily_leaderboard():
    await bot.wait_until_ready()
    while not bot.is_closed():
        now = datetime.now(IST)
        next_run = now.replace(hour=12, minute=0, second=0, microsecond=0)
        if now >= next_run:
            next_run += timedelta(days=1)

        wait_time = (next_run - now).total_seconds()
        print(f"🕒 Waiting {wait_time/3600:.2f} hours until 12 PM IST leaderboard...")
        await asyncio.sleep(wait_time)

        # ✅ Fetch leaderboard
        conn = sqlite3.connect("indian_sql_game.db")
        cursor = conn.cursor()

        cursor.execute("""
            SELECT players.name, scores.weekly_points, scores.overall_points 
            FROM players 
            JOIN scores ON players.user_id = scores.user_id
            WHERE scores.weekly_points > 0
            ORDER BY scores.weekly_points DESC 
            LIMIT 10
        """)
        results = cursor.fetchall()
        conn.close()

        current_week = datetime.now().isocalendar()[1]
        if results:
            leaderboard_msg = f"📊 **Top 10 Daily Leaderboard - Week {current_week}**\n"
            for i, (name, weekly, overall) in enumerate(results, 1):
                leaderboard_msg += f"{i}. {name} - {weekly} pts (**Overall: {overall}**)\n"
        else:
            leaderboard_msg = f"📊 **Top 10 Daily Leaderboard - Week {current_week}**\nNo users have scored yet today. Be the first to play!"

        # ✅ Send to announcement channel
        channel = bot.get_channel(announcement_channel_id)
        if channel:
            await channel.send(leaderboard_msg)

        await asyncio.sleep(60)  # Buffer to prevent double posts

@bot.command()
async def exportcsv(ctx):
    """Exports user activity, progress, and leaderboard data to a CSV file. Restricted to the admin only."""
    
    # ✅ Ensure only you can use this command
    if ctx.author.id != ADMIN_USER_ID:
        await ctx.send("❌ You do not have permission to use this command!")
        return

    # ✅ Connect to Database
    conn = sqlite3.connect("indian_sql_game.db")
    cursor = conn.cursor()

    # ✅ Fetch all user activity data
    cursor.execute("""
        SELECT 
            u.user_id, 
            u.name, 
            IFNULL(p.difficulty, 'N/A') AS difficulty, 
            IFNULL(p.correct_streak, 0) AS correct_streak, 
            IFNULL(p.incorrect_streak, 0) AS incorrect_streak, 
            IFNULL(p.streak_days, 0) AS streak_days, 
            IFNULL(s.overall_points, 0) AS overall_points, 
            IFNULL(s.weekly_points, 0) AS weekly_points
        FROM users u
        LEFT JOIN user_progress p ON u.user_id = p.user_id
        LEFT JOIN scores s ON u.user_id = s.user_id
    """)
    
    user_data = cursor.fetchall()

    # ✅ Define CSV filename
    csv_filename = "user_activity_export.csv"

    # ✅ Create & Write CSV
    with open(csv_filename, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        # ✅ Define Column Headers
        headers = ["User ID", "Name", "Difficulty", "Correct Streak", "Incorrect Streak", 
                   "Daily Streak Days", "Overall Points", "Weekly Points"]
        writer.writerow(headers)

        # ✅ Write User Data
        writer.writerows(user_data)

    conn.close()  # ✅ Close DB Connection

    # ✅ Send CSV file to Discord
    await ctx.send("📁 **User Activity Export:** Here is the latest data export.", file=discord.File(csv_filename))

    # ✅ Remove file after sending
    os.remove(csv_filename)

@bot.command()
async def exportquestions(ctx):
    """Admin-only command to export all SQL questions to a CSV file."""

    if ctx.author.id != ADMIN_USER_ID:  # Replace with your actual admin ID
        await ctx.send("❌ You are not authorized to use this command.")
        return

    try:
        import csv
        import os

        conn = sqlite3.connect("indian_sql_game.db")
        cursor = conn.cursor()

        cursor.execute("SELECT id, topic, difficulty, question, correct_answer, related_tables FROM questions")
        rows = cursor.fetchall()

        filename = "all_sql_questions.csv"
        with open(filename, "w", newline='', encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["ID", "Topic", "Difficulty", "Question", "Correct Answer", "Related Tables"])
            writer.writerows(rows)

        conn.close()

        await ctx.send("📁 **Here are all the SQL questions currently in the system:**", file=discord.File(filename))

        os.remove(filename)

    except Exception as e:
        await ctx.send(f"❌ Error while exporting questions: {e}")

@bot.command()
async def importcsv(ctx):
    """
    Admin-only command to import SQL questions from a CSV.
    CSV format: ID, Topic, Difficulty, Question, Correct Answer, Related Tables
    """
    if ctx.author.id != ADMIN_USER_ID:
        await ctx.send("❌ You are not authorized to use this command.")
        return

    if not ctx.message.attachments:
        await ctx.send("⚠️ Please attach a CSV file with the command.")
        return

    attachment = ctx.message.attachments[0]

    if not attachment.filename.endswith(".csv"):
        await ctx.send("⚠️ File must be a .csv")
        return

    file_path = f"./{attachment.filename}"
    await attachment.save(file_path)

    try:
        conn = sqlite3.connect("indian_sql_game.db")
        cursor = conn.cursor()
        inserted = 0

        with open(file_path, mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                topic = row["Topic"].strip()
                difficulty = row["Difficulty"].strip().lower()
                question = row["Question"].strip()
                correct_answer = row["Correct Answer"].strip()
                related_tables = row["Related Tables"].strip()

                if not all([topic, difficulty, question, correct_answer, related_tables]):
                    continue  # skip incomplete

                cursor.execute("""
                    INSERT INTO questions (topic, difficulty, question, correct_answer, related_tables)
                    VALUES (?, ?, ?, ?, ?)
                """, (topic, difficulty, question, correct_answer, related_tables))
                inserted += 1

        conn.commit()
        conn.close()
        os.remove(file_path)

        await ctx.send(f"✅ Successfully imported **{inserted}** questions from `{attachment.filename}`.")

    except Exception as e:
        await ctx.send(f"❌ Error importing CSV: {e}")

@bot.command()
async def redo(ctx):
    user = ctx.author
    conn = sqlite3.connect("indian_sql_game.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM question_history WHERE user_id = ?", (user.id,))
    conn.commit()
    conn.close()

    await user.send("✅ Your question history has been cleared. Use `!sql` to begin again!")

@bot.command()
async def skipredo(ctx):
    user = ctx.author
    await user.send("🎉 You've successfully completed all available SQL challenges! We'll add more questions soon. Stay tuned! 🙌")

@bot.command()
async def deletequestion(ctx, question_id: int):
    """Admin-only command to delete a question by its ID."""
    if ctx.author.id != ADMIN_USER_ID:
        await ctx.send("❌ You are not authorized to use this command.")
        return

    conn = sqlite3.connect("indian_sql_game.db")
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM questions WHERE id = ?", (question_id,))
    result = cursor.fetchone()

    if result:
        cursor.execute("DELETE FROM questions WHERE id = ?", (question_id,))
        conn.commit()
        await ctx.send(f"🗑️ Question with ID `{question_id}` has been deleted.")
    else:
        await ctx.send(f"⚠️ No question found with ID `{question_id}`.")

    conn.close()

# 🔄 Run the bot
bot.run(TOKEN)
