"""
SocialPulse AI - Comment Generator

Generates 55,000+ realistic social media comments for NLP training.
Comments are designed to exercise all sentiment and emotion categories.

Business Purpose:
    The NLP Sentiment Engine and Emotion Detection model need diverse,
    labeled training data. These synthetic comments simulate the real
    distribution of sentiment in creator content — heavy on positive
    and relatable comments, with realistic negative and confused signals.
"""

import time
import uuid
import logging
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np
import pandas as pd
from tqdm import tqdm

from backend.config import settings
from data.synthetic.generator import SyntheticDataGenerator

logger = logging.getLogger(__name__)


class CommentGenerator:
    """Generates 55,000+ topic-aware, labeled comments across a corpus of posts."""

    # Sentiment distribution in creator comment sections
    SENTIMENT_WEIGHTS = {
        "Highly Positive": 0.30,  # 30% highly positive
        "Positive": 0.25,  # 25% positive
        "Neutral": 0.20,  # 20% neutral questions/observations
        "Negative": 0.15,  # 15% mild disagreement/cynicism
        "Confused": 0.10,  # 10% seeking clarification
    }

    # Emotion distribution matching sentiment
    EMOTION_MAP = {
        "Highly Positive": ["Joy", "Hope", "Surprise"],
        "Positive": ["Joy", "Hope"],
        "Neutral": ["Surprise", "Hope"],
        "Negative": ["Sadness", "Anger", "Fear"],
        "Confused": ["Fear"],
    }

    EMOTION_WEIGHTS = {
        "Highly Positive": [0.60, 0.30, 0.10],
        "Positive": [0.70, 0.30],
        "Neutral": [0.30, 0.70],
        "Negative": [0.40, 0.45, 0.15],
        "Confused": [1.0],
    }

    # Highly realistic, topic-aligned templates by sentiment
    TEMPLATES = {
        "Highly Positive": {
            "Mental Health": [
                "This is exactly what I needed to hear today. Thank you so much!",
                "Saved this immediately. Sharing with everyone in my family.",
                "Why doesn't this have a million views? Life-changing advice.",
                "This hit so deep. I watched it three times already.",
                "Every single word of this resonated with me. Absolutely beautiful.",
            ],
            "Career": [
                "I used this exact script yesterday and got the job! Thank you!!!",
                "This is the most valuable 60 seconds on this platform. Incredible.",
                "Best career advice ever. Hands down.",
                "Saved! This is pure gold for anyone job hunting right now.",
                "Absolute game-changer. Re-writing my resume immediately.",
            ],
            "Relationships": [
                "This is the healthiest relationship advice I've ever heard.",
                "My partner and I watched this together and it opened such a beautiful chat.",
                "So true! Understanding this changed my marriage completely.",
                "This is a masterpiece on emotional intelligence.",
                "Highly, highly recommend everyone watch this. Hit the nail on the head!",
            ],
            "Fitness": [
                "This routine completely cured my lower back pain. You are a lifesaver!",
                "Down 15 pounds following your advice! Thank you so much!",
                "The most sensible fitness creator on here. No BS, just facts.",
                "Watching this during my rest set. Highly motivating!",
                "Amazing breakdown. Finally, science-backed fitness!",
            ],
            "Productivity": [
                "Time-blocking changed my life. Excellent explanation!",
                "This video doubled my daily output. Thank you!",
                "Literally the best productivity hack I've ever implemented.",
                "Pure value from start to finish. Subscribed immediately.",
                "This is the ultimate guide to getting things done. Phenomenal.",
            ],
            "Finance": [
                "Because of your videos, I finally started my index fund. Thank you!",
                "This made compound interest make sense in 60 seconds. Incredible.",
                "Best financial literacy video on the internet.",
                "Saved, liked, shared. Everyone needs to understand this.",
                "You explained this better than my college finance professor!",
            ],
            "Education": [
                "Active recall is the cheat code to learning. Incredible video!",
                "I aced my exam using this method! Thank you so much!",
                "This explanation is so elegant and simple. Brilliant work.",
                "You are an amazing teacher. Please never stop making videos.",
                "This is what real education looks like. Pure gold.",
            ],
            "Technology": [
                "This stack is bulletproof. Absolute pro advice.",
                "As a senior dev, I 100% agree with everything said here. Gold.",
                "This LLM explanation was so clean. Finally makes sense!",
                "Outstanding tech breakdown. Sending this to my team.",
                "The best tech channel on here. Period.",
            ],
        },
        "Positive": {
            "Mental Health": [
                "Very relatable. Learning to set boundaries slowly.",
                "Good reminder. Sometimes we forget to take care of ourselves.",
                "I like this perspective. Healing takes time.",
                "Needed this reminder today. Thanks for posting.",
                "This makes a lot of sense. Worth thinking about.",
            ],
            "Career": [
                "Solid advice. The ATS resume tips are very practical.",
                "Agree with this. Career pivoting is so normal now.",
                "Good points on salary negotiation. Worth trying.",
                "Nice breakdown. Resume writing is definitely an art.",
                "This is helpful. Currently preparing for an interview.",
            ],
            "Relationships": [
                "Good advice. Healthy communication is key.",
                "I like the concept of green flags. Very positive.",
                "Makes sense. Boundaries are tough but necessary.",
                "Nice perspective. Currently working on this in my relationship.",
                "Agree. Chemistry gets you started, compatibility keeps you going.",
            ],
            "Fitness": [
                "Good tips on consistency. That's always my biggest hurdle.",
                "Nice simple workout. Perfect for beginners.",
                "Agree on strength training. It makes a huge difference.",
                "Solid nutrition advice. Simple and actionable.",
                "Good form explanation. Helps a lot.",
            ],
            "Productivity": [
                "Nice routine. Might try waking up 30 mins earlier.",
                "Good tips. Time blocking definitely keeps you focused.",
                "Practical advice. Procrastination is a tough habit to break.",
                "I like this approach. Keeps things manageable.",
                "Helpful tips on organizing the week.",
            ],
            "Finance": [
                "Good basic guide. Simple investing is usually best.",
                "Practical tips on saving. Subscribed for more.",
                "Nice explanation of assets vs liabilities.",
                "Agree on high yield savings accounts. Easy win.",
                "Helpful finance tips. Good to start early.",
            ],
            "Education": [
                "Good study tips. The Feynman method is very useful.",
                "Nice explanation. Note taking is definitely key.",
                "Practical study routine. Thanks for sharing.",
                "Good points on active learning vs passive reading.",
                "Helpful guide for students.",
            ],
            "Technology": [
                "Nice tech stack. Very modern and scalable.",
                "Good points on AI. It's a great assistant tool.",
                "Python is definitely the best language to start with.",
                "Helpful explanation of neural nets. Good work.",
                "Solid coding advice. Practice is key.",
            ],
        },
        "Neutral": {
            "Mental Health": [
                "How long did it take you to establish these boundaries?",
                "What book would you recommend reading on this?",
                "Interesting. Do you think this applies to family relationships too?",
                "Is there a specific exercise you do to practice mindfulness?",
                "An interesting perspective on mental health.",
            ],
            "Career": [
                "Do you have a resume template we can download?",
                "How do you handle salary negotiation in a remote job?",
                "What if the company doesn't use ATS screening?",
                "Which job boards do you recommend using?",
                "Interesting points. How do you handle job hopping gaps?",
            ],
            "Relationships": [
                "What is the best way to start a conversation about boundaries?",
                "How do you distinguish between chemistry and compatibility?",
                "Would love a video on dealing with toxic friendships next.",
                "What if the other person refuses to communicate?",
                "Interesting. How do you handle conflict in the beginning?",
            ],
            "Fitness": [
                "How many times a week do you recommend doing this routine?",
                "What protein powder brand do you use?",
                "Can you show a progression for beginners?",
                "How long should this workout take to complete?",
                "Is it okay to do this cardio on rest days?",
            ],
            "Productivity": [
                "What app do you use for time-blocking?",
                "How do you handle distraction during deep work sessions?",
                "What is your sleep schedule like to wake up at 5 AM?",
                "Do you have a digital template for weekly planning?",
                "How do you adjust this routine for weekend schedules?",
            ],
            "Finance": [
                "Which index funds do you recommend for beginners?",
                "What is your opinion on high-yield savings accounts?",
                "How much of your income should you save vs invest?",
                "What brokerage platform do you use to invest?",
                "Can you explain the tax implications of this?",
            ],
            "Education": [
                "What is the best note-taking app in your opinion?",
                "How do you apply active recall to math-heavy subjects?",
                "How long do you study before taking a break?",
                "Do you recommend flashcards or summarizing?",
                "How do you stay focused during long study blocks?",
            ],
            "Technology": [
                "What are your thoughts on learning Rust vs Python?",
                "How do you deploy this specific backend stack?",
                "Which LLM api do you find most cost-effective?",
                "What laptop do you use for software development?",
                "How long did it take you to build this application?",
            ],
        },
        "Negative": {
            "Mental Health": [
                "This sounds nice in theory, but it's not realistic for busy people.",
                "Highly oversimplified. Boundaries don't work with toxic bosses.",
                "Another creator talking about mindfulness. Nothing new here.",
                "This didn't help me at all. Everyone's situation is different.",
                "A bit too optimistic. Sometimes therapy is the only answer.",
            ],
            "Career": [
                "Negotiating salary doesn't work in this recession. Bad advice.",
                "Job hopping is a great way to get blacklisted by recruiters.",
                "ATS checkers are a myth. Real people still read resumes.",
                "This advice only works for tech jobs. Not helpful for other fields.",
                "Easy to say, hard to do when you have bills to pay immediately.",
            ],
            "Relationships": [
                "Boundaries just push people away. Not a fan of this advice.",
                "Chemistry is what keeps a relationship alive. Compatibility is boring.",
                "This advice is way too idealistic. Real life is messy.",
                "Sounds like toxic positivity. Sometimes relationships just fail.",
                "Highly disagree. Communication only works if both want to.",
            ],
            "Fitness": [
                "Cardio is essential for heart health. Telling people to stop is dangerous.",
                "This diet plan is way too expensive for the average person.",
                "Not everyone wants to lift heavy weights. Stop gatekeeping fitness.",
                "Tried this routine and it hurt my shoulder. Be careful.",
                "This is not a realistic schedule for people working 9 to 5.",
            ],
            "Productivity": [
                "Waking up at 5 AM is a recipe for burnout. Terrible advice.",
                "Time blocking is way too rigid. Doesn't work with dynamic schedules.",
                "Another video telling us to buy books. Stop the hustle culture.",
                "Highly unrealistic for parents with young children.",
                "This productivity obsession is getting out of hand. Just relax.",
            ],
            "Finance": [
                "Investing $1000 right now is highly risky. Market is volatile.",
                "Saving $500 a month is impossible with inflation and high rent.",
                "High yield savings accounts barely beat inflation. Waste of time.",
                "This sounds like financial advice from someone who was born rich.",
                "You forgot to mention the massive fees on these platforms.",
            ],
            "Education": [
                "Active recall is exhausting and doesn't work for everyone.",
                "The Feynman technique is way too time-consuming for exams.",
                "This note-taking method is completely useless for lectures.",
                "Not everyone has 10 hours a day to study. Unrealistic.",
                "School grades don't matter in the real world anyway.",
            ],
            "Technology": [
                "This stack is way too over-engineered for a simple startup.",
                "AI is just a hype bubble. It's not going to replace anything.",
                "Python is too slow for production-scale systems. Bad choice.",
                "This coding roadmap is completely unrealistic for self-taught devs.",
                "You missed the most critical security flaws in this setup.",
            ],
        },
        "Confused": {
            "Mental Health": [
                "I don't understand how boundaries differ from just being mean?",
                "Wait, is mindfulness the same thing as meditation?",
                "I'm confused. How do I know if I'm overwhelmed or just lazy?",
                "Can you explain what you meant by protecting your peace?",
                "Is it possible to have too many boundaries?",
            ],
            "Career": [
                "What does ATS actually stand for? I'm lost.",
                "Wait, do I send the resume as a PDF or Word doc? You said both.",
                "I don't get how job hopping helps if recruiters hate it?",
                "How do you negotiate if they don't give a salary range first?",
                "What is a salary script? Where do I find it?",
            ],
            "Relationships": [
                "How is compatibility different from just being friends?",
                "Wait, is a green flag just the opposite of a red flag?",
                "I'm confused. How do I set boundaries without starting an argument?",
                "What if they agree to the boundary but break it the next day?",
                "Does chemistry always fade? That sounds depressing.",
            ],
            "Fitness": [
                "Wait, does lifting weights make women look bulky? I'm scared.",
                "Is it better to do cardio before or after weights? Confused.",
                "What is the difference between body fat and weight? Aren't they same?",
                "I don't get it. Should I eat surplus or deficit to build muscle?",
                "What counts as a high-protein meal exactly?",
            ],
            "Productivity": [
                "What is time-blocking? How does it differ from a schedule?",
                "Wait, do I block out my sleep time too on the calendar?",
                "I'm lost. How do you beat procrastination by counting backward?",
                "What do you do if your blocked time gets interrupted?",
                "Is deep work just another word for studying?",
            ],
            "Finance": [
                "What is the difference between an index fund and a stock?",
                "Wait, does high yield mean high risk? I don't get it.",
                "Is an asset the same thing as equity? Confused.",
                "How does compound interest actually grow if you don't add money?",
                "What brokerage platform is safe? There are so many.",
            ],
            "Education": [
                "How do you practice active recall if you don't have flashcards?",
                "Wait, how do you explain a topic to a child if it's advanced physics?",
                "Is note-taking during a lecture better than just listening?",
                "What is the Feynman technique exactly? Can you repeat?",
                "How do you study without memorizing? That makes no sense.",
            ],
            "Technology": [
                "What is the difference between an LLM and ChatGPT?",
                "Wait, is Python a front-end or back-end language?",
                "Is a framework the same thing as a programming language?",
                "I don't understand how AI generates code. Is it copy-pasting?",
                "What is a tech stack? Is it software or hardware?",
            ],
        },
    }

    def __init__(self, seed: int = 42) -> None:
        self.seed = seed
        np.random.seed(seed)
        self.output_dir = settings.app.data_dir / "synthetic"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_comments(
        self, posts_df: pd.DataFrame, target_count: int = 55000
    ) -> pd.DataFrame:
        """Generates a corpus of 55,000+ topic-aware, labeled comments linked to posts.

        Args:
            posts_df: The generated posts DataFrame.
            target_count: Target number of comments to generate.

        Returns:
            pd.DataFrame: Comments DataFrame.
        """
        logger.info(
            f"Generating synthetic comments corpus ({target_count} total records)..."
        )

        # 1. Distribute comments across posts based on views
        # Posts with higher views get exponentially more comments
        views = posts_df["views"].values
        # Softmax-like or power-law distribution of comments
        probs = views**0.6
        probs /= probs.sum()

        # Draw post indexes for each comment
        post_indexes = np.random.choice(len(posts_df), size=target_count, p=probs)

        # Pre-draw sentiments in bulk
        sentiments = np.random.choice(
            list(self.SENTIMENT_WEIGHTS.keys()),
            size=target_count,
            p=list(self.SENTIMENT_WEIGHTS.values()),
        )

        comments_data = []

        # Speed up lookups
        posts_topics = posts_df["topic"].values
        posts_ids = posts_df["post_id"].values
        posts_platforms = posts_df["platform"].values
        posts_dates = posts_df["posted_at"].values

        logger.info("Assembling comments...")
        for i in tqdm(range(target_count)):
            p_idx = post_indexes[i]
            post_id = posts_ids[p_idx]
            platform = posts_platforms[p_idx]
            topic = posts_topics[p_idx]
            posted_date = posts_dates[p_idx]

            sentiment = sentiments[i]

            # Select emotion matching sentiment
            emotions = self.EMOTION_MAP[sentiment]
            e_weights = self.EMOTION_WEIGHTS[sentiment]
            emotion = np.random.choice(emotions, p=e_weights)

            # Select template
            templates_list = self.TEMPLATES[sentiment][topic]
            template = np.random.choice(templates_list)

            # Add small random variations (punctuation, extra words) to simulate human typing
            text = self._add_noise_to_comment(template)

            # Likes on comments (lognormal based, highly positive comments get more likes)
            likes_mean = 2.5 if sentiment == "Highly Positive" else 1.2
            comment_likes = int(np.random.lognormal(mean=likes_mean, sigma=1.0))
            comment_likes = max(0, min(comment_likes, 2500))

            # Comment timestamp (sometime after the post was published, up to 30 days later)
            days_after = np.random.exponential(
                scale=3.0
            )  # Most comments happen in the first few days
            days_after = min(days_after, 30.0)

            # Convert posted_date (datetime or timestamp)
            if isinstance(posted_date, str):
                p_dt = datetime.fromisoformat(posted_date.replace("Z", ""))
            else:
                p_dt = pd.to_datetime(posted_date).to_pydatetime()

            comment_date = p_dt + timedelta(
                days=days_after,
                hours=np.random.randint(0, 24),
                minutes=np.random.randint(0, 60),
            )

            # Safeguard against future date
            if comment_date > datetime.utcnow():
                comment_date = datetime.utcnow()

            comment_id = f"C_{uuid.uuid4().hex[:12]}"

            comments_data.append(
                {
                    "comment_id": comment_id,
                    "post_id": post_id,
                    "platform": platform,
                    "comment_text": text,
                    "sentiment": sentiment,
                    "emotion": emotion,
                    "comment_date": comment_date,
                    "likes": comment_likes,
                    "processed": False,
                }
            )

        df = pd.DataFrame(comments_data)
        return df

    def _add_noise_to_comment(self, text: str) -> str:
        """Add small typing noise (extra emojis, caps, trailing punctuation) for realism."""
        noise_type = np.random.choice(
            ["none", "emoji", "caps", "punctuation"], p=[0.6, 0.2, 0.1, 0.1]
        )

        if noise_type == "emoji":
            emojis = ["🔥", "🙌", "💯", "❤️", "👏", "👍", "👀", "✨", "🧠", "😮"]
            selected = np.random.choice(emojis, size=np.random.randint(1, 3))
            return f"{text} {''.join(selected)}"
        elif noise_type == "caps" and len(text) < 100:
            # Emphasize some words
            words = text.split()
            if words:
                idx = np.random.randint(0, len(words))
                words[idx] = words[idx].upper()
                return " ".join(words)
        elif noise_type == "punctuation":
            # Add exclamation or question marks
            if text.endswith("."):
                return text[:-1] + np.random.choice(["!", "!!!", "??", "!!"])
            else:
                return text + np.random.choice(["!", "!!!"])

        return text

    def save(self, df: pd.DataFrame) -> Path:
        """Save comments DataFrame to CSV.

        Args:
            df: Generated comments DataFrame.

        Returns:
            Path: Saved CSV path.
        """
        csv_path = self.output_dir / "comments.csv"
        df.to_csv(csv_path, index=False)
        logger.info(f"Saved synthetic comments corpus to {csv_path}")
        return csv_path


if __name__ == "__main__":
    # Orchestrator block that runs both generator scripts to establish the synthetic foundation
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s"
    )

    start_time = time.time()

    # 1. Generate Posts
    post_gen = SyntheticDataGenerator()
    posts_df = post_gen.generate_posts(count_per_platform=6000)
    post_gen.save(posts_df)
    post_gen.print_summary(posts_df)

    # 2. Generate Comments
    comment_gen = CommentGenerator()
    comments_df = comment_gen.generate_comments(posts_df, target_count=55000)
    comment_gen.save(comments_df)

    print("\n" + "=" * 60)
    print("SYNTHETIC DATA CORPUS CREATION COMPLETE!")
    print(f"Total Posts: {len(posts_df)}")
    print(f"Total Comments: {len(comments_df)}")
    print(f"Total Ingestion Time: {time.time() - start_time:.2f}s")
    print("=" * 60)
