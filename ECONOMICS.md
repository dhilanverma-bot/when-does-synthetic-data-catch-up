# Economics of human demonstration data and synthetic video (checked 2026-12-21)

Pages were read through a fetch tool that returns a model-written summary. Re-check quotes and numbers before citing. **Worker pay, buyer price and company spend are different things; do not mix them.** "Snippet only" means the page was not retrieved and the figure comes from a search result; do not cite it.

## Short answer

- **Price:** there is no market price. Public asking prices for egocentric footage run from $2.40 to $270 per hour. No confirmed transaction price was found.
- **Spend:** no audited total was found, and no disclosed robot-data spend by any frontier AI lab.
- **Worker pay:** about $1 to $50 per hour, depending on country, task and terms.

## 1. Company statements (self-reported, not audited)

| Who | Statement | Date | URL |
|---|---|---|---|
| Figure | "Committed to spend over $1B the next 12 months on **data and compute**" (not split). $15M paid to contributors so far; over 16M videos | 2026-08-25 | https://figure.ai/news/introducing-index |
| Figure | Raised over $1B (Series C); funds include starting human video collection. No data budget given | 2025-09-16 | https://www.figure.ai/news/series-c |
| Figure | Project Go-Big: passive egocentric video in Brookfield homes. No cost given | 2025-09-18 | https://www.figure.ai/news/project-go-big |
| Scale AI | Over 100,000 physical-AI production hours. No price | 2025-09-24 | https://scale.com/blog/physical-ai |
| Scale AI | Over 150,000 hours delivered for physical AI and robotics in 2025. No price | 2026-01-22 | https://scale.com/blog/scales-next-era-building-for-2026 |
| Handshake | "Everyday Tasks Video Contributor", up to $15/hr (worker pay). No buyer price | read 2026-12-21 | https://joinhandshake.com/ai/opportunities/ |

The same Handshake role is described in search results as up to $15 per **accepted** hour of video (snippet only), so pay per hour worked could be lower.

## 2. Press reporting (named outlets)

| Figure | What it is | Source and date | URL |
|---|---|---|---|
| $15/h | micro1 recorder in Nigeria, worker pay | MIT Technology Review, 2026-04-01 | https://www.technologyreview.com/2026/04/01/1134863/humanoid-data-training-gig-economy-2026-breakthrough-technology/ |
| Over $100M per year | Robotics firms' spend on real-world data from micro1 and similar. **An estimate by micro1's CEO**, who sells this data | same article | same |
| Tens of thousands of hours | micro1's footage, company claim | same article | same |
| Up to $50/h; up to $20/h; about $150/h for technical tasks | micro1 CEO; a Craigslist post by another startup; Encord cofounder | Entrepreneur, recapping Business Insider, 2025-10-10 | https://www.entrepreneur.com/business-news/ai-robotics-companies-will-pay-to-watch-you-cook-and-clean/498204 |
| $1/h base | Human Archive worker pay, India; $8.2M raised | TechCrunch, 2026-05-26 | https://techcrunch.com/2026/05/26/human-archive-taps-into-indias-services-startups-to-collect-data-for-physical-ai/ |
| ₹250 to ₹400/h (about $2.63 to $4.20) | Other firms' pay, via Economic Times | same article | same |
| About $2.60/h (about $120 a month) | Two recorders in Karur, India | NPR via KUOW, 2026-10-14 | https://www.kuow.org/npr-news/2026-10-14/these-workers-help-train-robots-who-could-one-day-steal-their-jobs |
| No amount | DoorDash pays couriers per task for training video | TechCrunch, 2026-03-19 | https://techcrunch.com/2026/03/19/doordash-launches-a-new-tasks-app-that-pays-couriers-to-submit-videos-to-train-ai/ |
| "Over $100M" ARR (whole company, not robotics) | micro1 claim; says it is building a robotics pre-training set | TechCrunch, 2025-12-04 | https://techcrunch.com/2025/12/04/micro1-a-scale-ai-competitor-touts-crossing-100m-arr |

## 3. Vendor asking prices and unverified claims

Sellers' own pages. A listed price is not a sale.

| Seller | Price per hour | Note | Date | URL |
|---|---|---|---|---|
| Human Motion Data | $2.40 off the shelf (10,000 h for $24,000), non-exclusive; custom work quoted only | Egocentric | inventory as of Nov 2026 | https://humanmotiondata.com/ |
| Robotics Center | $90 to $270 egocentric; $450 to $1,200 teleoperation; 10 h minimum | Listings | undated | https://www.roboticscenter.ai/marketplace |
| Robotics Center | Cost per usable demo $3.75 to $20 in-house; managed $50 (50 demos) to $7 (5,000); operators $25 to $50/h | Blog | 2026-03-31 | https://roboticscenter.ai/blog/robot-data-collection-cost |
| DexSet | $15 to $40 egocentric; $28 to $60 per raw teleop hour; annotation $8 to $25 extra; QA rejects 15 to 30% of egocentric episodes | Its own benchmarks, not a market survey | 2026-07-02 | https://dexset.ai/blogs/robot-training-data-costs-pricing-complete-2026/ |

**A figure to treat with care.** [DemoFoundry](https://arxiv.org/html/2611.34671) uses $290 per usable teleoperation hour and cites the Robotics Center blog above. The page as opened on 2026-12-21 did not contain $290. It may have changed; do not repeat the number without checking.

### Mercor (snippet only: mercor.com returned HTTP 403)

- Business hosting program: $12 to $18 per approved hour. https://www.mercor.com/robotics/ (undated). A third-party guide that says it checked the page on 2026-11-11 gives the same range: https://origindatapartners.com/physical-ai/companies-that-pay-to-record-work
- US household video contributor: $10 to $15/h. https://work.mercor.com/jobs/list_AAABnvqibotaC6N9Df5Jsbmj/household-activity-video-contributor-us-based (undated)
- No Mercor buyer price or robotics revenue was found.

### Not available

- Buyer prices charged by Handshake, Mercor, micro1 or Scale.
- What OpenAI, Google DeepMind, Anthropic, Meta or other frontier labs pay for robot or egocentric data.
- Contract sizes, accepted-hour yields, or audited revenue for robotics data.
- Market forecasts (for example $3B or more over two years) appeared only in search snippets; left out.

## 4. GPU cost of synthetic video

### Sources

| Item | Value | URL (read 2026-12-21) |
|---|---|---|
| Cosmos-Predict2.5-2B, one 5 s 1280x704 clip | 228.8 s on H100 SXM; 378.5 s on H100 PCIe; 32.54 GB VRAM | https://huggingface.co/nvidia/Cosmos-Predict2.5-2B |
| Lambda list price per GPU-hour | H100 SXM 1x $4.89 (8x $4.59); H100 PCIe $3.79; taxes extra | https://lambda.com/pricing |
| DemoFoundry generation | $0.765 per 30 s three-view demo (15.3 GPU-min at an assumed $3/h); plus about $9 one-time planning per task | https://arxiv.org/html/2611.34671 |
| SUN (simulation-based production, not video generation) | $0.51 per GPU-hour (A6000); 13.63 GPU-hours ($6.95) controller setup | https://arxiv.org/html/2608.31167 |
| Virtual try-on pipeline | About 695 s on one H100 per 15 s clip; no dollar figure | https://arxiv.org/html/2611.05163 |

### My arithmetic (estimates, not reported figures)

| Case | Per clip | Per hour of generated video |
|---|---|---|
| Cosmos, H100 SXM at $4.89/h | 228.8 s = $0.31 per 5 s | 720 clips = about $224 |
| Cosmos, H100 PCIe at $3.79/h | 378.5 s = $0.40 per 5 s | about $287 |
| Try-on pipeline at $4.89/h | 695 s = $0.94 per 15 s | about $227 |

These exclude rejected clips, model loading, idle time, pose extraction, verification, storage, training and staff time. Cost per **usable** hour = cost per generated hour / acceptance rate: at 50% acceptance, $224 becomes about $448.

**Implication.** On these list prices, raw generated video from a large model is not automatically cheaper per hour than listed egocentric footage ($2.40 to $270). Cheaper GPUs, batching or smaller models change this. A break-even claim needs measured yield and downstream value per hour, neither of which this project has measured.
