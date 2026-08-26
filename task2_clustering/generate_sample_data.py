"""
One-off script that generated the original sample documents shipped in
data/economics.txt, data/entertainment.txt and data/politics.txt.

These are ORIGINAL sentences written for this coursework project (not copied
from any news outlet), combining topic-specific vocabulary and varied
sentence templates so each category has a clearly distinguishable
vocabulary profile for the clustering algorithm, while still reading as
natural, varied text. This script is kept here for transparency/reproducibility
-- you do not need to re-run it (the .txt files are already provided), but you
can run it again to regenerate a fresh randomised batch, or extend it with
your own templates/vocabulary.

For REAL, citable news content, use fetch_bbc_rss.py instead/in addition,
which pulls live BBC RSS headlines & summaries with attribution.
"""
import random
from pathlib import Path

random.seed(42)
DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_DIR.mkdir(exist_ok=True)

N_PER_CATEGORY = 40

# ---------------------------------------------------------------------------
# ECONOMICS
# ---------------------------------------------------------------------------
econ_subjects = [
    "The central bank", "The finance ministry", "Analysts at the trading desk",
    "The national statistics office", "Economists surveyed this week",
    "The chancellor", "The World Bank", "The International Monetary Fund",
    "Regional manufacturers", "Retail chains", "The stock market",
    "Bond investors", "Small business owners", "The housing sector",
    "Export-focused firms", "The labour ministry",
]
econ_actions = [
    "raised interest rates by a quarter point to curb persistent inflation",
    "projected that gross domestic product growth would slow next quarter",
    "reported that unemployment fell to its lowest level in a decade",
    "lowered its forecast for consumer spending amid rising household debt",
    "unveiled a new fiscal budget aimed at reducing the deficit",
    "disclosed that the trade balance improved after a surge in exports",
    "forecast a mild recession if energy prices keep climbing",
    "calculated that wage growth has outpaced inflation for the first time in years",
    "cautioned that supply chain disruptions are pushing up manufacturing costs",
    "verified that the stock market rallied on stronger corporate earnings",
    "observed that mortgage rates are squeezing first-time home buyers",
    "indicated that quantitative easing could be tapered later this year",
    "estimated that tax revenues rose thanks to stronger corporate profits",
    "documented a sharp increase in the cost of living for low-income households",
    "cautioned that a currency devaluation could trigger imported inflation",
    "highlighted growing investment in renewable energy infrastructure",
    "acknowledged that productivity growth remains weak despite record employment",
    "flagged a widening trade deficit with major trading partners",
    "introduced subsidies to support struggling small and medium enterprises",
    "measured a rebound in consumer confidence after months of decline",
]
econ_docs = []
for i in range(N_PER_CATEGORY):
    s = random.choice(econ_subjects)
    a = random.choice(econ_actions)
    extra = random.choice([
        "", " Markets reacted cautiously to the news.",
        " The announcement came ahead of next month's budget review.",
        " Officials say further measures may follow if conditions worsen.",
        " The figures were released in the latest quarterly economic report.",
        " Investors are watching closely for the next policy meeting.",
    ])
    econ_docs.append(f"{s} {a}.{extra}".strip())

# ---------------------------------------------------------------------------
# ENTERTAINMENT
# ---------------------------------------------------------------------------
ent_subjects = [
    "The award-winning director", "A chart-topping pop star", "The film studio",
    "The streaming platform", "A veteran Hollywood actor", "The music label",
    "Fans at the premiere", "The television network", "A rising indie band",
    "The box office", "Critics at the film festival", "The talent show judges",
    "A best-selling author", "The theatre production", "The comic-con crowd",
    "An acclaimed screenwriter",
]
ent_actions = [
    "premiered the trailer for a highly anticipated movie sequel",
    "topped the singles chart for a third consecutive week",
    "scheduled a world concert tour beginning next spring",
    "won the top prize at the international film festival",
    "renewed a new season after record-breaking streaming numbers",
    "surprised fans with a collaboration with a rival pop artist",
    "shattered opening weekend box office records",
    "earned a standing ovation at the star-studded red-carpet premiere",
    "inked a multi-million dollar deal with a major streaming service",
    "finalised casting for the upcoming superhero blockbuster",
    "dropped a surprise album with no prior promotion",
    "landed multiple award nominations ahead of next month's ceremony",
    "rescheduled the concert due to unexpected scheduling conflicts",
    "delighted audiences with an unexpected cameo appearance on stage",
    "sparked online buzz after a bold red carpet fashion choice",
    "kicked off a reunion tour after a decade-long hiatus",
    "posted behind-the-scenes footage that went viral overnight",
    "cast the leads for a highly anticipated musical adaptation",
    "marked a milestone anniversary with a special live performance",
    "teased fresh music during a surprise late-night talk show appearance",
]
ent_docs = []
for i in range(N_PER_CATEGORY):
    s = random.choice(ent_subjects)
    a = random.choice(ent_actions)
    extra = random.choice([
        "", " Fans took to social media to share their excitement.",
        " Tickets are expected to sell out within hours.",
        " Reviews have been overwhelmingly positive so far.",
        " The announcement dominated entertainment headlines this week.",
        " A follow-up project is already reportedly in development.",
    ])
    ent_docs.append(f"{s} {a}.{extra}".strip())

# ---------------------------------------------------------------------------
# POLITICS
# ---------------------------------------------------------------------------
pol_subjects = [
    "The prime minister", "The opposition leader", "Parliament", "The president",
    "The foreign secretary", "The ruling party", "Local council members",
    "The election commission", "Cabinet ministers", "The senate committee",
    "Government officials", "The coalition government", "The president's office",
    "Members of the assembly", "The defence secretary", "The interior ministry",
]
pol_actions = [
    "drafted a new policy to reform the national health service",
    "faced a parliamentary vote of no confidence after weeks of turmoil",
    "called for early elections following the coalition's collapse",
    "ratified a landmark trade agreement with neighbouring countries",
    "tabled a controversial immigration bill amid public protests",
    "pledged to increase funding for public education next year",
    "condemned the opposition's proposed changes to voting laws",
    "convened emergency talks over rising tensions at the border",
    "passed a new climate policy after months of parliamentary negotiation",
    "faced criticism for delays in passing the annual government budget",
    "legislated sweeping reforms to the criminal justice system",
    "convened with foreign leaders to discuss regional security cooperation",
    "defended the administration's handling of the ongoing crisis",
    "drafted new legislation to tighten regulations on social media",
    "warned that the upcoming referendum could reshape the constitution",
    "launched a parliamentary inquiry into allegations of electoral fraud",
    "carried out a cabinet reshuffle following the minister's resignation",
    "appealed for unity after a divisive parliamentary debate",
    "criticised the rival party's stance on defence spending",
    "brokered a new round of peace talks with opposition groups",
]
pol_docs = []
for i in range(N_PER_CATEGORY):
    s = random.choice(pol_subjects)
    a = random.choice(pol_actions)
    extra = random.choice([
        "", " The move has divided lawmakers along party lines.",
        " Opposition figures were quick to respond.",
        " The announcement is expected to dominate this week's headlines.",
        " Analysts say the decision could have long-term political consequences.",
        " A parliamentary debate on the issue is scheduled for next week.",
    ])
    pol_docs.append(f"{s} {a}.{extra}".strip())


def _dedupe(lst):
    seen = set()
    out = []
    for x in lst:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


econ_docs = _dedupe(econ_docs)
ent_docs = _dedupe(ent_docs)
pol_docs = _dedupe(pol_docs)

(DATA_DIR / "economics.txt").write_text("\n".join(econ_docs), encoding="utf-8")
(DATA_DIR / "entertainment.txt").write_text("\n".join(ent_docs), encoding="utf-8")
(DATA_DIR / "politics.txt").write_text("\n".join(pol_docs), encoding="utf-8")

print(f"Wrote {len(econ_docs)} economics, {len(ent_docs)} entertainment, "
      f"{len(pol_docs)} politics documents to {DATA_DIR}")
