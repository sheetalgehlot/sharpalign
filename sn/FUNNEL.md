# Sharpalign sales funnel (social media + Google SEO to purchase)

## The idea in one line
Attract people with free, useful content -> send them to ONE specific product page -> let them try a free sample -> collect their email -> sell with a small time-limited offer -> ask for a review and a referral.

## 1. Traffic sources

### Google SEO (slow, free, lasts)
- The site has a **/guides/** section (9 articles to start). Each one targets a search people really type, for example "15 minute Indian dinner ideas" or "gratitude journal prompts".
- Each guide links to the matching product category. That is the path: Google -> guide -> product.
- Add **2 new guides per month**. Easiest: open the admin page, choose the **Guides** tab, write the article and press Publish (it goes live after the next publish). You can also add a text file in the `guides/` folder. Articles shorter than 250 words are hidden from Google until you expand them; aim for 600+.
- Add real, longer descriptions (200+ words) to every product in the admin page.
- Submit `https://sharpalign.shop/sitemap.xml` in Google Search Console after every deploy.

### Social media (fast, needs daily posting)
Pick ONE platform per niche so you do not spread thin:
| Niche | Best platform | Content that works |
|---|---|---|
| Kids stories | Instagram Reels, YouTube Shorts, Facebook groups for parents | 20-second page-flip of a story, "bedtime idea" posts |
| Cooking | Instagram Reels, YouTube Shorts, WhatsApp channel | 15-minute recipe videos, printable shopping list as the hook |
| Journals | Instagram carousels, Pinterest | "5 gratitude prompts" carousels, pin each journal page |
| Trading | YouTube, Telegram | Educational explainers only. Always add "not investment advice" |
| Website templates | LinkedIn, X, YouTube | Screen recording: template to live site in 5 minutes |

## 2. The landing step
- Never send people to the home page from an ad or post. Send them to the **product page** (best) or the **category page**.
- Use tracking links so you can see what works. Example:
  `https://sharpalign.shop/cooking/christmas-dough-magic-30-eggless-christmas-doughs/?utm_source=instagram&utm_medium=reel&utm_campaign=christmas-launch`
- Put that link in your bio, or use a link tool such as Linktree pointing to your best 3 products.

## 3. Convert them
1. **Free sample PDF** on every product (admin > Products > Upload sample PDF). This is your best conversion tool.
2. **Look inside** pictures (up to 12 per product).
3. **Launch offers** in `campaign.json` (time-limited). The site shows a countdown automatically.
4. **Bundles** (admin > Bundles) with a countdown for people who bought one item.
5. **Share buttons** (WhatsApp, Telegram, Facebook, X) are now on every product page.

## 4. After purchase
- Thank-you page and email are automatic.
- Ask for a **review** after 3 days. Real reviews give you star ratings in Google.
- The **referral link** (10% credit) makes buyers your sales team. Tell them on WhatsApp.

## 5. Weekly routine (about 5 hours)
- Mon: write or expand one guide.
- Tue-Fri: post one short video or carousel per day, each with a tracking link.
- Sat: check Search Console (which searches bring clicks) and your Razorpay orders.
- Sun: pick the best-performing post and make 2 more like it.

## 6. Numbers to watch
| Metric | Healthy starting target |
|---|---|
| Visitor -> sample download | 5 to 10% |
| Sample download -> purchase | 5 to 10% |
| Overall visitor -> purchase | 1 to 3% |
Roughly: 100 buyers need about 4,000 visitors. Fix the weakest step first, not all at once.

## 7. Before you launch (checklist)
- [ ] Upload every PDF and cover image (without them, pages show "Out of stock" to Google).
- [ ] Set `owner_email` in `config.json` (it may still say you@sharpalign.shop; or set OWNER_EMAIL in Netlify).
- [ ] Add your social links in `config.json` under `social`.
- [ ] Turn on Razorpay international payments if you want USD/EUR/GBP sales.
- [ ] Show only REAL reviews. Fake reviews can cause a Google penalty and legal trouble.
- [ ] Have the prize/leaderboard rules checked by a lawyer (contest rules in India).
