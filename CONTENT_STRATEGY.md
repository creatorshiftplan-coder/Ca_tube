# Content Strategy — Reference Plan

Reference document for the Ca_tube channel strategy. Treat this as the source of truth when making content, pipeline, or prioritization decisions in this repo.

## What we're building

A daily current-affairs video (30–60 facts/day, sourced from ca-bot's Google Sheet, bilingual Hindi/English), plus a broader content ecosystem — Shorts and long-form myth-busting/data videos — all feeding one YouTube channel. Powered by JobsTrackr data and a zero-cost, Termux/Mac-based automation pipeline.

## Customer / audience

Indian government job aspirants — SSC, Railway (RRB), State Police, Banking, and UPSC candidates.

**Key insight from research:** Railway and SSC/state police have by far the largest aspirant pools (20–50 lakh+ applicants per cycle), even though UPSC carries more prestige. UPSC-style coaching content is already saturated. **Railway/police is the underserved, highest-reach audience** — it should get more weight than the content mix currently reflects.

## Goal

Build a sustainable, largely-automated content pipeline (current affairs videos + Shorts + long-form) that grows a YouTube channel serving this audience — using tools already on hand (ca-bot, JobsTrackr, free-tier LLMs) — without ongoing cost or heavy manual labor once stabilized.

## Principles — what we favor

- **Data-backed, factual content** over generic motivational fluff — citations, real applicant/vacancy numbers, verified 7th Pay Commission/DA/UPS figures
- **Automation and zero-cost/local-first tooling** — Termux compatibility, free-tier LLM chains, no compiled dependencies
- **Bilingual (Hindi/English) delivery**
- **Structured, repeatable pipelines** (Sheet → LLM → approval → publish) over one-off manual editing
- **Contrarian/myth-busting and data-shock framing** for engagement (e.g. "why 90% of toppers don't study 10 hours," real selection-rate numbers)

## Anti-goals — what we avoid

- Manual, unscalable workflows — light editing acceptable short-term, must become automatic
- Generic UPSC-coaching-style content that doesn't differentiate the channel
- Paid tools or cloud costs
- Unverified or vague claims — prefer research-backed tags over hype
- Committing/pushing code without explicit sign-off first

## Rollout approach

1. **First few days:** light manual editing/review, catch LLM mistakes (bad summarization, translation errors) via the existing Telegram approval gate
2. **Then:** fix recurring issues in the pipeline
3. **Then:** automate fully once trusted
