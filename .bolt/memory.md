# Project memory

## Product intent & audience

- Telegram bot helping Ethiopians prepare for the driving license theory exam; content in Amharic with optional English.
- Audience: Ethiopian driving students; promotion via Facebook/TikTok (landing page drives traffic to the bot).
- Core features: question bank (5 categories: road signs, traffic rules, right of way, safety, vehicle basics), practice by category, timed mock exam, road-sign flashcards, review-mistakes mode, progress tracking with readiness %, freemium (10 questions/day free vs. paid unlimited), manual payment approval via telebirr/CBE screenshot, school referral commissions, admin commands (add/edit questions, stats, broadcast).
- User supplies real questions; repo ships 20 bilingual sample questions to validate format.
- Delivered alongside the bot: mobile-first one-page HTML landing page (Amharic/English) with "Open Bot" button.

## Brand personality & voice

- Bilingual Amharic-first; encouraging, learner-oriented tone for exam prep.
- Admin-facing copy (approvals, reports) is practical and businesslike.

## Visual design & UX direction

- Landing page: mobile-first single page (most traffic from phones), large CTA "Open Bot" button, Amharic/English copy; bot username placeholder to swap before publishing.
- In-bot UX: language choice at start, menu-driven modes, inline Approve/Reject buttons on payment screenshots, flashcards that reveal answers, progress surfaced as readiness % plus weak-category highlights.

## Decisions, constraints & rationale

- Stack (user-specified): Python 3.11, aiogram 3, SQLite, .env config, Docker; targets cheap VPS or Railway/Render. Runs via `python -m bot.main` or `docker compose up -d --build`.
- Built as standalone Python project despite Node-based Bolt scaffold; not run live in this environment (no pip) — validated by syntax compile + JSON validation only; needs one real run with bot token/admin ID in `.env` before promotion.
- Payment flow is manual: bot forwards user's telebirr/CBE screenshot to admin with Approve/Reject; approval instantly unlocks access and records school commission if a referral code applies.
- Tunable values centralized in a settings file: mock exam (30 questions, 40 min, 60% pass), free daily limit (10), paid tier price/duration (90 days used), commission amounts.
- Referrals: per-school unique code + invite link; `/report` shows commissions owed per school. Admin: `/stats` (users, paid, revenue), `/broadcast` (supports photos), `/addquestion` via pasted text.

## Open questions & assumptions

- Placeholders still to fill: actual bot name, price, mock exam question count/pass mark, commission amount.
- Real question bank not yet populated by the user; sample questions are temporary.
- Deploy target (VPS vs Railway/Render) and bot token/admin ID not yet configured.
- Runtime behavior unverified (no live run in this environment).