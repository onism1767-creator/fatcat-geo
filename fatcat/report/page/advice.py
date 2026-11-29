"""What each advice card says, in words a site owner without any programming can act on.

The owner, 2026-11-28: the cards could not be understood (研究名没有说明是论文、什么时候、说了什么; 黑点没有引导; 改什么读不懂).
So every card carries four things: what to do, how to tell whether it worked, why we suggest it (each study with
who wrote it, when, what it found and a link) and which results it came from.

The studies and their findings come from the evidence registry and the research notes beside it
(你的网页被增强了快上/docs/研究/第三方线引用步-证据条目候选-2026-10-28.md, every page opened that day).
"""
from __future__ import annotations

# who can do it
WHO = {
    "zh": {"words": "改文字就能做", "web": "需要管网站的人帮忙", "outreach": "需要联系别人"},
    "en": {"words": "Editing text is enough", "web": "Needs whoever runs your site", "outreach": "Needs outreach"},
}

# card -> the step and the row its trigger squares belong to, and who can do it
CARDS = {
    "EVIDENCE_STRUCT_V1": {"step": "find", "line": "own", "who": "web"},
    "EVIDENCE_COVERAGE_PAGE_V1": {"step": "find", "line": "own", "who": "web", "questions": True},
    "EVIDENCE_THIRDPARTY_RETRIEVAL_V1": {"step": "find", "line": "third", "who": "outreach"},
    "EVIDENCE_QUOTABLE_V1": {"step": "cite", "line": "own", "who": "words"},
    "EVIDENCE_STATS_V1": {"step": "cite", "line": "own", "who": "words"},
    "EVIDENCE_FAQ_V1": {"step": "cite", "line": "own", "who": "words", "questions": True},
    "EVIDENCE_THIRDPARTY_PUBLISHER_V1": {"step": "cite", "line": "third", "who": "outreach", "list": "sites"},
    "EVIDENCE_THIRDPARTY_CITED_PAGE_GAP_V1": {"step": "cite", "line": "third", "who": "outreach", "list": "pages"},
    "EVIDENCE_THIRDPARTY_LISTICLE_V1": {"step": "cite", "line": "third", "who": "outreach"},
    "EVIDENCE_THIRDPARTY_REVIEW_PROFILE_V1": {"step": "cite", "line": "third", "who": "outreach", "weeks": "4 到 8"},
    "EVIDENCE_ACCESS_ROBOTS_V1": {"who": "web", "strength": "official"},
    "EVIDENCE_FACT_PAGE_V1": {"who": "web", "strength": "thin"},
}

# Titles for the two cards that were named after a file path.
TITLES = {
    "zh": {"EVIDENCE_ACCESS_ROBOTS_V1": "在 robots.txt 里单独写明，允许 AI 搜索的爬虫访问",
           "EVIDENCE_FACT_PAGE_V1": "加一个写清公司基本信息的页面"},
    "en": {"EVIDENCE_ACCESS_ROBOTS_V1": "Write out in robots.txt that AI search crawlers may visit",
           "EVIDENCE_FACT_PAGE_V1": "Add a page that states the basic facts about your company"},
}

DO = {
    "zh": {
        "EVIDENCE_COVERAGE_PAGE_V1": (
            "列出用户常问的问题。下面这几道是这次问过、并且很少搜到你官网的题。",
            "每个问题单独写一个页面，开头两三句话直接回答，下面再展开。",
            "每个页面都写真实、具体的内容，不要一次批量生成很多空页面。"),
        "EVIDENCE_THIRDPARTY_RETRIEVAL_V1": (
            "找出回答这类问题的测评、榜单和对比文章。",
            "联系作者，提供准确的产品资料，请他们评测或收录你。",
            "付费合作要标明，不要伪造推荐。"),
        "EVIDENCE_QUOTABLE_V1": (
            "挑访客最常看的几个页面。",
            "把每页最重要的结论写成一句单独看得懂的话，放在段落开头。例如“这款手机适合第一次用智能手机的人”，后面接理由。",
            "只写有依据的结论。"),
        "EVIDENCE_STATS_V1": (
            "在页面里写出可以核实的数字，例如价格、规格、测试结果。",
            "每个数字旁边写清出处。下面“页面内容检查”里列出了这次没写出处的页面。",
            "只写真实的数字。"),
        "EVIDENCE_FAQ_V1": (
            "收集用户常问的问题，可以从下面这几道题开始。",
            "在相关页面加一段“常见问题”，一问一答。",
            "只放和这一页主题有关的问题。"),
        "EVIDENCE_THIRDPARTY_PUBLISHER_V1": (
            "看下面的名单。这些网站在 AI 回答这类问题时被引用过，被引用的那一页没有提到你。",
            "从里面挑媒体和评测网站，联系他们做真实的报道或评测。其他手机厂商自己的网站跳过。",
            "不要靠发通稿或不标明的付费软文，AI 很少引用它们。"),
        "EVIDENCE_THIRDPARTY_CITED_PAGE_GAP_V1": (
            "看下面的名单。AI 回答这类问题时引用过这些文章，文章里没有提到你。",
            "联系作者，请他们把你补进去，其他厂商自己的页面跳过。只提供事实和资料，不要求对方改评价。",
            "如果需要付费，请对方标明是付费内容。"),
        "EVIDENCE_THIRDPARTY_LISTICLE_V1": (
            "找“最好的手机”“怎么选”这类榜单和对比文章。“看看 AI 回答这类问题时已经在引用哪些别人写的文章”那张卡里的名单可以直接用。",
            "争取被收录，例如把样机寄给评测者、提供准确参数。付费上榜要标明，也不能指定名次。",
            "不要在自己的网站上写一篇把自己排第一的榜单。"),
        "EVIDENCE_THIRDPARTY_REVIEW_PROFILE_V1": (
            "在 AI 引用过的网站里，找让用户打分、写评价的平台。一个都没有的话，这一条可以先不做。",
            "有的话，在平台上认领或建好官方页面，邀请真实用户写评价。",
            "不刷评价，不用好处换好评。"),
        "EVIDENCE_ACCESS_ROBOTS_V1": (
            "把下面这几行发给管网站的人，请他加到现在的 robots.txt 末尾，原来的内容不要删。",
            "以后改给所有爬虫的那一组规则时，这几组要一起改。",
            "网站前面如果有防火墙或 CDN，请他确认那里没有挡住这些爬虫。"),
        "EVIDENCE_FACT_PAGE_V1": (
            "通读下面这份页面内容，确认每一条都是真的。",
            "请管网站的人建一个新页面（地址可以用 /facts），或者放进已有的“关于我们”页面，样式用网站原来的。",
            "页面底部的日期是读取信息的日期。以后信息变了，页面要跟着改。"),
    },
    "en": {
        "EVIDENCE_COVERAGE_PAGE_V1": (
            "List the questions people often ask. These were asked in this run and seldom turned up your own site.",
            "Give each question a page of its own. Answer it in the first two or three sentences, then go into detail.",
            "Put real, specific content on every page. Do not generate a batch of empty ones."),
        "EVIDENCE_THIRDPARTY_RETRIEVAL_V1": (
            "Find the reviews, rankings and comparisons that answer these questions.",
            "Contact the authors with accurate product information and ask them to review or include you.",
            "Label paid work, and never fake an endorsement."),
        "EVIDENCE_QUOTABLE_V1": (
            "Pick the pages visitors see most.",
            "Write each page's main conclusion as one sentence that makes sense on its own, at the start of a paragraph, such as “This phone suits a first-time smartphone user”, followed by the reason.",
            "Write only conclusions you can back up."),
        "EVIDENCE_STATS_V1": (
            "Put numbers people can check on the page, such as prices, specifications and test results.",
            "Say where each number comes from, right beside it. The page content checks below list the pages that did not.",
            "Use only real numbers."),
        "EVIDENCE_FAQ_V1": (
            "Collect the questions people often ask. These from the run are a start.",
            "Add a “Common questions” section to the related page, each question with its answer.",
            "Keep to questions about that page's subject."),
        "EVIDENCE_THIRDPARTY_PUBLISHER_V1": (
            "Look at the list below. AI answers to these questions cited these sites, and the cited page did not name you.",
            "Pick the media and review sites and ask them for real coverage. Skip other makers' own sites.",
            "Do not rely on press releases or unlabelled paid articles. AI seldom cites them."),
        "EVIDENCE_THIRDPARTY_CITED_PAGE_GAP_V1": (
            "Look at the list below. AI answers to these questions cited these articles, and they do not name you.",
            "Ask the authors to add you, skipping other makers' own pages. Give facts and material, and do not ask them to change their judgement.",
            "If payment is involved, ask for it to be labelled."),
        "EVIDENCE_THIRDPARTY_LISTICLE_V1": (
            "Find rankings and comparisons such as “best phones” and “how to choose”. The list under the card about articles AI already cites is a start.",
            "Get included, for example by sending reviewers a sample and accurate specifications. Label paid placement, and do not ask for a rank.",
            "Do not publish a list on your own site that ranks you first."),
        "EVIDENCE_THIRDPARTY_REVIEW_PROFILE_V1": (
            "Among the sites AI cited, look for platforms where users rate and review. If there are none, leave this card for now.",
            "If there are, claim or create your official page and invite real users to review.",
            "Never fake reviews or trade anything for a good one."),
        "EVIDENCE_ACCESS_ROBOTS_V1": (
            "Send the lines below to whoever runs your site and ask them to add them at the end of the current robots.txt, keeping what is there.",
            "When the rules for all crawlers change later, change these groups too.",
            "If a firewall or CDN sits in front of the site, ask them to check it does not block these crawlers."),
        "EVIDENCE_FACT_PAGE_V1": (
            "Read the page below through and make sure every line is true.",
            "Ask whoever runs your site to add it as a new page (/facts works), or to put it on your existing About page, in the site's own style.",
            "The date at the foot is the day the information was read. Update the page when facts change."),
    },
}

# One short line on what the file or setting is, shown above the steps.
WHAT_IS = {
    "zh": {"EVIDENCE_ACCESS_ROBOTS_V1": "robots.txt 是网站给爬虫看的一份清单，写着哪些地方可以进、哪些不可以。这次读到的清单已经让搜索爬虫进得来。这个改动把 AI 搜索的爬虫单独列出来写清楚，不改变谁能进。",
           "EVIDENCE_FACT_PAGE_V1": "一张专门写公司名称、官网、别的叫法和一句话介绍的页面。"},
    "en": {"EVIDENCE_ACCESS_ROBOTS_V1": "robots.txt is the list a site shows crawlers, saying where they may and may not go. The one we read already lets search crawlers in. This change names the AI search crawlers in a group of their own and does not change who gets in.",
           "EVIDENCE_FACT_PAGE_V1": "One page that states your company name, official site, other names and a one-sentence description."},
}

CHECK = {
    "zh": {
        "measure": "改完后等 {weeks} 周，用同一批问题再测一次，看第 {n} 步“{name}”里“{line}”的次数有没有变多。这次各家 AI 平均是每 100 次回答里 {value} 次。",
        "EVIDENCE_ACCESS_ROBOTS_V1": "改完后再做一次第 1 步的检查，确认搜索爬虫仍然全部允许。",
        "EVIDENCE_FACT_PAGE_V1": "改完后等 2 到 4 周再测一次，看直接问起你时，AI 的介绍有没有变得更准确。",
    },
    "en": {
        "measure": "Wait {weeks} weeks after the change, measure again with the same questions, and see whether “{line}” in step {n}, {name}, happens more often. This time the average across the AIs was {value} of every 100 answers.",
        "EVIDENCE_ACCESS_ROBOTS_V1": "After the change, run the step 1 check again and make sure all search crawlers are still allowed.",
        "EVIDENCE_FACT_PAGE_V1": "Wait 2 to 4 weeks, measure again, and see whether AI describes you more accurately when asked about you directly.",
    },
}

# How strong the research is, as the tags and the how-to box say it.
STRENGTH = {
    "zh": {"official": "依据：平台官方文档", "thin": "研究支持：很弱"},
    "en": {"official": "Basis: platforms' own documents", "thin": "Research support: very weak"},
}

# Each study: (name, who and when, kind, link, finding). Kind: paper / preprint / company / platform / ours / practice.
KIND = {
    "zh": {"paper": "学术论文", "preprint": "未经同行评审的论文", "company": "公司发布的数据", "official": "官方说明", "ours": "我们自己的观察", "practice": "行业常识"},
    "en": {"paper": "Academic paper", "preprint": "Paper not yet peer reviewed", "company": "Company data", "official": "Official documentation", "ours": "Our own observation", "practice": "Common practice"},
}
SUPPORT = {"zh": {"yes": "支持", "indirect": "间接支持", "no": "结果不同"}, "en": {"yes": "Supports", "indirect": "Indirect support", "no": "Found otherwise"}}

SOURCES = {
    "sageo": ("SAGEO Arena", {"zh": "Kim 等，KDD 2026", "en": "Kim et al., KDD 2026"}, "paper", "https://arxiv.org/abs/2602.12187",
              {"zh": "在模拟完整搜索过程的实验里，把标题和结构化标记写清楚有助于页面被搜到。只改正文的话，页面被搜到和被引用的次数反而少了。",
               "en": "In an experiment that simulated the whole search process, clear titles and structured markup helped pages get found. Rewriting only the body text made them found and cited less."}),
    "cseo": ("C-SEO Bench", {"zh": "Puerto 等，NeurIPS 2025", "en": "Puerto et al., NeurIPS 2025"}, "paper", "https://arxiv.org/abs/2506.11097",
             {"zh": "换 6 个领域重新测，多数改写方法没有明显效果。让页面排在 AI 读到的材料最前面，作用大得多。",
              "en": "Retested across six fields, most rewriting methods had no clear effect. Getting the page to the front of what the AI reads mattered far more."}),
    "geo": ("GEO: Generative Engine Optimization", {"zh": "Aggarwal 等，KDD 2024", "en": "Aggarwal et al., KDD 2024"}, "paper", "https://arxiv.org/abs/2311.09735",
            {"zh": "在模拟的 AI 搜索里，给页面加上引语或数据，回答里出自这一页的内容最多增加约四成。测的是已经被搜到的页面。",
             "en": "In a simulated AI search, adding quotations or statistics raised the share of the answer drawn from the page by up to about 40%, for pages that had already been found."}),
    "practice": ("", {"zh": "网页搜索的通常做法", "en": "Usual practice in web search"}, "practice", "",
                 {"zh": "一个页面专门回答一个问题，更容易被这个问题搜到。没有专门针对 AI 的实验。",
                  "en": "A page that answers one question is easier to find for that question. No experiment has tested this for AI."}),
    "chen": ("What Drives AI Citations?", {"zh": "Chen 和 Koudas，2026 年 10 月", "en": "Chen and Koudas, October 2026"}, "preprint", "https://arxiv.org/abs/2610.15033",
             {"zh": "约 14 万条回答里，ChatGPT 引用的网页全部来自它自己的搜索结果，47% 的引用来自它不搜索也叫得出名字的网站。",
              "en": "Across about 143,000 answers, every page ChatGPT cited was in its own search results, and 47% of citations went to sites it could name without searching."}),
    "dai": ("Media Source Matters More Than Content", {"zh": "Dai 等，EMNLP 2025", "en": "Dai et al., EMNLP 2025"}, "paper", "https://aclanthology.org/2025.emnlp-main.872",
            {"zh": "对照实验里，模型挑来源主要看是哪家媒体，文章内容的影响小。",
             "en": "In controlled experiments, models picked sources mainly by which outlet it was, far less by what the article said."}),
    "yang": ("News Source Citing Patterns in AI Search Systems", {"zh": "Yang，2025 年", "en": "Yang, 2025"}, "preprint", "https://arxiv.org/abs/2507.05301",
             {"zh": "约 36.6 万条引用里，新闻类引用集中在少数几家媒体。", "en": "Across about 366,000 citations, news citations concentrated on a few outlets."}),
    "schuster": ("Whose Facts Win?", {"zh": "Schuster 等，2026 年", "en": "Schuster et al., 2026"}, "preprint", "https://arxiv.org/abs/2601.03746",
                 {"zh": "实验里，模型更偏向机构发布的来源。", "en": "In experiments, models favoured sources published by institutions."}),
    "muckrack": ("What AI is reading", {"zh": "Muck Rack（公关软件公司），2026 年", "en": "Muck Rack, a PR software company, 2026"}, "company", "https://muckrack.com/blog/ai-citations-for-pr",
                 {"zh": "2500 万条引用里，付费稿和软文只占 0.3%。", "en": "Of 25 million cited links, paid and advertorial pages were 0.3%."}),
    "zhang": ("Source Coverage and Citation Bias", {"zh": "Zhang 等，2025 年", "en": "Zhang et al., 2025"}, "preprint", "https://arxiv.org/html/2512.09483v1",
              {"zh": "除了 ChatGPT，AI 引用的网站按访问量排名比谷歌引用的低。网站访问量大，不等于 AI 更爱引用。",
               "en": "Apart from ChatGPT, AI search cited less visited sites than Google did. A busy site is not one AI cites more."}),
    "scrunch": ("What happens when you crown yourself #1", {"zh": "Scrunch（做 AI 可见度服务的公司），2026 年 9 月", "en": "Scrunch, an AI visibility company, September 2026"}, "company",
                "https://scrunch.com/blog/what-happens-when-you-crown-yourself-number-1-listicles-impact-on-ai-answers/",
                {"zh": "被引用的第三方对比页写到品牌以后，AI 推荐它的比例从约 4% 升到约 7%。中立的对比页带来的推荐远多于品牌自己写的榜单。",
                 "en": "When a cited third-party comparison page came to name a brand, recommendations rose from about 4% to about 7%. Neutral comparisons led to far more recommendations than brands' own lists."}),
    "ahrefs_exp": ("Self-Promotional Content Works, Until It Backfires", {"zh": "Ahrefs（搜索工具公司），2026 年 7 月", "en": "Ahrefs, a search software company, July 2026"}, "company",
                   "https://ahrefs.com/blog/self-promotional-content-ai-seo-experiment/",
                   {"zh": "老品牌新增的 AI 提及，94% 来自第三方页面。", "en": "94% of an established brand's new AI mentions came through third-party pages."}),
    "ours": ("", {"zh": "FatCat GEO 的一次测量，2026 年 9 月", "en": "One FatCat GEO measurement, September 2026"}, "ours", "",
             {"zh": "问品类问题时，AI 很少引用写到该品牌的第三方网页。只测了一个品牌。",
              "en": "On category questions the AI rarely cited third-party pages that named the brand. One brand only."}),
    "ahrefs_lists": ("Do Self-Promotional Best Lists Boost ChatGPT Visibility?", {"zh": "Ahrefs，2025 年 12 月", "en": "Ahrefs, December 2025"}, "company",
                     "https://ahrefs.com/blog/best-lists-research/",
                     {"zh": "750 个品类问题里，被引用的网页有 43.8% 是“最好的某某”这类榜单。", "en": "For 750 category questions, 43.8% of cited pages were “best of” lists."}),
    "peec_wix": ("The content types most cited by LLMs", {"zh": "Peec AI 和 Wix，2026 年 3 月", "en": "Peec AI and Wix, March 2026"}, "company",
                 "https://www.wix.com/studio/ai-search-lab/research/content-types-most-cited-by-llms",
                 {"zh": "问哪家好的时候，约四成引用指向榜单。专业服务类被引最多的榜单里，八成是第三方写的。",
                  "en": "For buying questions about 40% of citations went to lists. Among the most cited lists in professional services, eight in ten were written by third parties."}),
    "seer_lists": ("The Listicle Window Is Closing", {"zh": "Seer Interactive（营销代理公司），2026 年 2 月", "en": "Seer Interactive, a marketing agency, February 2026"}, "company",
                   "https://www.seerinteractive.com/insights/the-listicle-window-is-closing-in-ai-search-30-decline-mom",
                   {"zh": "ChatGPT 对榜单的引用一个月里少了三成。", "en": "ChatGPT's citations of lists fell 30% in a month."}),
    "seer_reviews": ("Study of 800K AI responses", {"zh": "Seer Interactive，2026 年 5 月，由评价平台 Trustpilot 推广", "en": "Seer Interactive, May 2026, promoted by the review platform Trustpilot"}, "company",
                     "https://www.seerinteractive.com/insights/study-of-800k-ai-responses-how-reviews-shape-brand-presence-in-ai-search",
                     {"zh": "80 万条回答里，没有评价页面的品牌，引用比例的中位数是 1%，有 1 到 13 条评价的是 53.5%。只说明两件事一起出现。",
                      "en": "Across 800,000 answers, brands with no review profile had a median citation rate of 1%, those with 1 to 13 reviews 53.5%. It shows only that the two go together."}),
    "g2": ("Do More G2 Reviews Mean More AI Visibility?", {"zh": "评价平台 G2 发布，2025 年 10 月", "en": "Published by the review platform G2, October 2025"}, "company",
           "https://learn.g2.com/do-more-g2-reviews-mean-more-ai-visibility",
           {"zh": "评价数量多 10%，被引用只多约 2%。", "en": "10% more reviews went with only about 2% more citations."}),
    "profound": ("AI Platform Citation Patterns", {"zh": "Profound（做 AI 可见度服务的公司），2025 年 6 月", "en": "Profound, an AI visibility company, June 2025"}, "company",
                 "https://www.tryprofound.com/blog/ai-platform-citation-patterns",
                 {"zh": "G2 占 ChatGPT 引用的 1.1%。Perplexity 引用最多的十个网站里有 G2、Yelp 和 TripAdvisor。",
                  "en": "G2 was 1.1% of ChatGPT's citations. Perplexity's ten most cited sites included G2, Yelp and TripAdvisor."}),
    "peec_engines": ("Most-cited domains by engine", {"zh": "Peec AI，2026 年 3 月", "en": "Peec AI, March 2026"}, "company",
                     "https://docs.peec.ai/research/most-cited-domains-by-engine.md",
                     {"zh": "G2 只进了 Perplexity 引用最多的前五名。", "en": "G2 made the top five only on Perplexity."}),
    "together": ("", {"zh": "观察到的现象", "en": "An observed pattern"}, "practice", "",
                 {"zh": "这两件事常常一起出现，还没有人做过对照实验。", "en": "The two often appear together, and no controlled experiment has tested it."}),
    "openai_bots": ("OpenAI crawlers", {"zh": "OpenAI 官方文档", "en": "OpenAI documentation"}, "official", "https://developers.openai.com/api/docs/bots",
                    {"zh": "在 robots.txt 里挡住它的搜索爬虫，网站就不会出现在它的搜索回答里。", "en": "Blocking its search crawler in robots.txt keeps a site out of its search answers."}),
    "claude_bots": ("Claude crawlers", {"zh": "Anthropic 官方文档", "en": "Anthropic documentation"}, "official", "https://support.claude.com/en/articles/8896518",
                    {"zh": "说明了每个爬虫的用途，以及怎样用 robots.txt 控制它。", "en": "Says what each of its crawlers is for and how robots.txt controls it."}),
    "perplexity_bots": ("Perplexity crawlers", {"zh": "Perplexity 官方文档", "en": "Perplexity documentation"}, "official", "https://docs.perplexity.ai/guides/bots",
                        {"zh": "建议在 robots.txt 里允许它的搜索爬虫，网站才能出现在它的结果里。", "en": "Recommends allowing its search crawler in robots.txt so a site can appear in its results."}),
}

# card -> (source, what it says about this card)
REFS = {
    "EVIDENCE_STRUCT_V1": (("sageo", "yes"), ("cseo", "indirect")),
    "EVIDENCE_COVERAGE_PAGE_V1": (("sageo", "indirect"), ("practice", "indirect")),
    "EVIDENCE_THIRDPARTY_RETRIEVAL_V1": (("ours", "yes"), ("cseo", "indirect")),
    "EVIDENCE_QUOTABLE_V1": (("geo", "yes"), ("cseo", "no")),
    "EVIDENCE_STATS_V1": (("geo", "yes"), ("cseo", "no")),
    "EVIDENCE_FAQ_V1": (("together", "indirect"),),
    "EVIDENCE_THIRDPARTY_PUBLISHER_V1": (("chen", "yes"), ("dai", "yes"), ("zhang", "no"), ("yang", "yes"), ("schuster", "yes"), ("muckrack", "yes")),
    "EVIDENCE_THIRDPARTY_CITED_PAGE_GAP_V1": (("chen", "yes"), ("scrunch", "yes"), ("ahrefs_exp", "yes"), ("ours", "indirect")),
    "EVIDENCE_THIRDPARTY_LISTICLE_V1": (("ahrefs_lists", "yes"), ("scrunch", "yes"), ("seer_lists", "no"), ("peec_wix", "yes")),
    "EVIDENCE_THIRDPARTY_REVIEW_PROFILE_V1": (("seer_reviews", "yes"), ("g2", "no"), ("profound", "indirect"), ("peec_engines", "indirect")),
    "EVIDENCE_ACCESS_ROBOTS_V1": (("openai_bots", "yes"), ("claude_bots", "yes"), ("perplexity_bots", "yes")),
    "EVIDENCE_FACT_PAGE_V1": (("together", "indirect"),),
}

UI = {
    "zh": {
        "do": "要做什么", "check": "改完怎么看有没有用", "why": "为什么这么建议", "from": "这条建议从哪些结果来",
        "more_refs": "再看 {n} 项研究", "read": "看原文",
        "from_p": "格子里是现在每 100 次回答里“{line}”的次数。珊瑚色的格子是这张卡片要解决的地方，在这些格子里，第 {n} 步“{name}”是最该先改的一步。其他格子要么这一步还可以，要么别的步骤更要紧。",
        "from_key": "这张卡片要解决的地方", "from_other": "其他结果",
        "sites": "AI 引用过、被引页面没提到你的网站", "pages": "AI 引用过、没提到你的文章",
        "cited_n": "{n} 次回答引用", "pages_more": "再看 {n} 个",
        "questions": "这次问过的题",
        "struct_a": "第一件：在首页加一段给机器看的公司信息",
        "struct_a_p": "这段信息写在网页代码里，访客看不到。搜索引擎和 AI 用它认出你的公司名称和网址。下面这几条是从你的网站和测量设置里抄来的。",
        "struct_a_decide": "发出去之前先定两件事",
        "struct_a_name": "公司名称用“{site}”还是“{yours}”？网站给机器看的信息里写的是 {site}，你建项目时填的是 {yours}。下面的代码用的是 {site}。",
        "struct_a_home": "首页是不是已经有这样一段？这次没能读到首页，请管网站的人先看一眼，有了就不要重复加。",
        "struct_a_send": "定好以后，把下面整段复制给管网站的人。",
        "struct_a_msg": "请把下面这段代码放进首页 {url} 的 <head> 里。放之前请先确认首页还没有同样的公司信息（Organization）。",
        "struct_b": "第二件：把 {n} 个页面的标题改清楚",
        "struct_b_p": "每个网页有三处介绍自己：浏览器标签上的标题、页面里最大的那行字、搜索结果里标题下面的一段简介。",
        "struct_b_table": "这次读到要改的页面",
        "struct_b_do": "给每一页写一个说清楚这一页讲什么的标题，例如可穿戴设备页写成“Xiaomi Wearables”，页面里加一行意思相同的大标题。很多建站后台在页面设置里就能改标题和简介，改不了的话，把这张表发给管网站的人。",
        "col_page": "页面", "col_title": "现在的标题", "col_fix": "要改的地方",
        "issue_h1": "缺页面里的大标题", "issue_dup": "和另外 {n} 个页面标题相同", "issue_desc": "缺简介", "issue_name": "标题里没有公司名", "issue_none": "没有发现问题",
        "copy_table": "复制这张表", "copy_code": "复制这段", "file_robots": "要加的内容", "file_facts": "页面内容", "file_facts_code": "页面代码",
        "facts_name": "公司名称", "facts_aliases": "别的叫法", "facts_url": "官网", "facts_desc": "一句话介绍",
        "send_robots": "看要加的内容（发给管网站的人）", "send_facts": "复制整页代码给管网站的人",
    },
    "en": {
        "do": "What to do", "check": "How to tell whether it worked", "why": "Why we suggest it", "from": "Which results this comes from",
        "more_refs": "{n} more studies", "read": "Read the source",
        "from_p": "Each square shows how many of every 100 answers {line_lower}. The coral squares are what this card is for: there, step {n}, {name}, is the first thing to fix. In the other squares this step is fine, or another step needs fixing first.",
        "from_key": "What this card is for", "from_other": "Other results",
        "sites": "Sites AI cited, on a page that did not name you", "pages": "Articles AI cited that do not name you",
        "cited_n": "cited in {n} answers", "pages_more": "{n} more",
        "questions": "Questions asked in this run",
        "struct_a": "First: add a short block about your company to the home page",
        "struct_a_p": "It sits in the page's code where visitors do not see it. Search engines and AI use it to recognise your company name and address. These lines were copied from your site and your measurement settings.",
        "struct_a_decide": "Settle two things before you send it",
        "struct_a_name": "Should the company name be “{site}” or “{yours}”? Your site's machine-readable data says {site}; you entered {yours} when you set up the project. The code below uses {site}.",
        "struct_a_home": "Does the home page already have such a block? We could not read the home page this time. Ask whoever runs your site to look first, and do not add a second one.",
        "struct_a_send": "Then copy all of this to whoever runs your site.",
        "struct_a_msg": "Please put the code below inside the <head> of the home page {url}. Check first that the home page does not already have Organization data.",
        "struct_b": "Second: make the titles of {n} pages say what they are",
        "struct_b_p": "A page introduces itself in three places: the title on the browser tab, the biggest heading on the page, and the short description under the title in search results.",
        "struct_b_table": "Pages to change",
        "struct_b_do": "Give each page a title that says what it is about, for example “Xiaomi Wearables” for the wearables page, and a big heading on the page that says the same. Many site builders let you change titles and descriptions in each page's settings. If yours does not, send this table to whoever runs your site.",
        "col_page": "Page", "col_title": "Title now", "col_fix": "To fix",
        "issue_h1": "No main heading", "issue_dup": "Same title as {n} other pages", "issue_desc": "No description", "issue_name": "Title does not name the company", "issue_none": "Nothing found",
        "copy_table": "Copy this table", "copy_code": "Copy", "file_robots": "What to add", "file_facts": "Page content", "file_facts_code": "Page code",
        "facts_name": "Company name", "facts_aliases": "Also known as", "facts_url": "Official site", "facts_desc": "In one sentence",
        "send_robots": "See the lines to add, for whoever runs your site", "send_facts": "Copy the whole page's code for whoever runs your site",
    },
}

# The Chinese for the page title issues as the Improve step writes them.
LINE_LOWER = {"find_own": "found your own site", "find_third": "found other pages about you", "cite_own": "linked to your own site", "cite_third": "linked to other pages about you"}


# ---- cards that a measurement or the site reading can also produce (not in the run the drafts were made from)
CARDS.update({
    "EVIDENCE_ACCESS_REACHABLE_V1": {"step": "read", "who": "web"},
    "EVIDENCE_ACCESS_CDN_VERIFY_V1": {"step": "read", "who": "web"},
    "EVIDENCE_ACCESS_SSR_V1": {"step": "read", "who": "web"},
    "EVIDENCE_ACCESS_SITEMAP_V1": {"step": "read", "who": "web"},
    "EVIDENCE_CORRECT_SOURCES_V1": {"step": "describe", "who": "outreach"},
    "EVIDENCE_TITLE_QUERY_MATCH_V1": {"step": "find", "line": "own", "who": "words", "questions": True},
    "EVIDENCE_PRICE_SPECS_COMPARISON_V1": {"step": "cite", "line": "own", "who": "words"},
    "EVIDENCE_ANSWER_FIRST_V1": {"step": "cite", "line": "own", "who": "words"},
})
LEVEL = {"zh": {"A": "依据：平台官方文档", "B": "研究支持：中等", "C": "研究支持：初步", "D": "研究支持：很弱"},
         "en": {"A": "Basis: platforms' own documents", "B": "Research support: moderate", "C": "Research support: early", "D": "Research support: very weak"}}
DO["zh"].update({
    "EVIDENCE_STRUCT_V1": ("挑最重要的几个页面。", "给每页写一个说清这一页讲什么、回答什么问题的标题，页面里加一行意思相同的大标题。", "标题要和页面内容一致，不要堆关键词。"),
    "EVIDENCE_ACCESS_REACHABLE_V1": ("请管网站的人检查首页能不能正常打开，服务器有没有返回错误。", "检查跳转有没有绕成圈。", "改完后再做一次第 1 步的检查。"),
    "EVIDENCE_ACCESS_CDN_VERIFY_V1": ("请管网站的人打开 CDN 或防火墙后台。", "按各家 AI 公布的官方地址名单放行它们的爬虫，不要一刀切拦掉所有机器人。", "在后台确认这些爬虫的访问没有再被拦。"),
    "EVIDENCE_ACCESS_SSR_V1": ("请管网站的人把重要内容直接写进网页代码里，不要只靠脚本加载。", "改完后用“查看网页源代码”确认正文在里面。"),
    "EVIDENCE_ACCESS_SITEMAP_V1": ("请管网站的人生成一份网站地图（sitemap）。", "在 robots.txt 里用 Sitemap: 一行写出它的地址。"),
    "EVIDENCE_CORRECT_SOURCES_V1": ("在 AI 常引用的第三方页面里找过时或错误的信息。", "联系对方，提供准确的资料，请他们更正。", "只请求更正事实，不要求删掉真实的评价。"),
    "EVIDENCE_TITLE_QUERY_MATCH_V1": ("让页面标题和大标题用提问者的说法，下面几道题可以参考。", "每个小问题配一个小标题。", "只写页面真的回答了的问题，不要为每种问法单独建页。"),
    "EVIDENCE_PRICE_SPECS_COMPARISON_V1": ("在页面上写明价格和规格。", "需要时加一张和同类产品的对比表，只比能核实的项目。", "价格有变化时同步更新。"),
    "EVIDENCE_ANSWER_FIRST_V1": ("在页面开头用一两句话直接回答这一页要回答的问题。", "开头的回答要是页面内容支持的事实。"),
})
DO["en"].update({
    "EVIDENCE_STRUCT_V1": ("Pick your most important pages.", "Give each one a title that says what it covers and which question it answers, and a main heading that says the same.", "Keep titles true to the page and do not stuff keywords."),
    "EVIDENCE_ACCESS_REACHABLE_V1": ("Ask whoever runs your site to check that the home page loads and the server returns no errors.", "Check that redirects do not go in circles.", "Then run the step 1 check again."),
    "EVIDENCE_ACCESS_CDN_VERIFY_V1": ("Ask whoever runs your site to open the CDN or firewall settings.", "Let AI crawlers through by the official address lists their companies publish, instead of blocking every bot.", "Confirm in the logs that they are no longer blocked."),
    "EVIDENCE_ACCESS_SSR_V1": ("Ask whoever runs your site to put important content in the page's code rather than loading it with scripts.", "Use “view source” to confirm the text is there."),
    "EVIDENCE_ACCESS_SITEMAP_V1": ("Ask whoever runs your site to publish a sitemap.", "Name its address on a Sitemap: line in robots.txt."),
    "EVIDENCE_CORRECT_SOURCES_V1": ("Find outdated or wrong information on the third-party pages AI cites.", "Contact them with accurate facts and ask for a correction.", "Ask only for factual corrections, never for removal of honest reviews."),
    "EVIDENCE_TITLE_QUERY_MATCH_V1": ("Word page titles and headings the way people ask. The questions below are examples.", "Give each smaller question its own subheading.", "Restate only questions the page answers, and do not make a page for every phrasing."),
    "EVIDENCE_PRICE_SPECS_COMPARISON_V1": ("State prices and specifications on the page.", "Add a comparison table with similar products where it helps, comparing only what can be checked.", "Update the page when prices change."),
    "EVIDENCE_ANSWER_FIRST_V1": ("Answer the page's main question in one or two sentences at the top.", "That answer must be a fact the page supports."),
})
CHECK["zh"].update({"access": "改完后再做一次第 1 步的检查，看这一项有没有变成“看起来没问题”。", "describe": "改完后等 2 到 4 周再测一次，看直接问起你时，AI 的介绍有没有变得更准确。"})
CHECK["en"].update({"access": "After the change, run the step 1 check again and see whether this item now looks good.", "describe": "Wait 2 to 4 weeks, measure again, and see whether AI describes you more accurately when asked about you directly."})
SOURCES.update({
    "vendor_docs": ("", {"zh": "各平台官方爬虫文档", "en": "Platforms' official crawler documentation"}, "official", "",
                    {"zh": "爬虫能不能进来、要不要运行脚本，以各家公司自己公布的说明为准。", "en": "What crawlers need to get in is set out in each company's own documentation."}),
    "wgc": ("What Gets Cited", {"zh": "SIGIR 2026", "en": "SIGIR 2026"}, "paper", "https://arxiv.org/abs/2605.25517",
            {"zh": "在受控实验里，页面里出现提问中的词、写明价格和规格、有对比内容时，更容易被引用。测的是模拟环境。",
             "en": "In controlled trials, pages that used the question's words, stated prices and specifications or compared products were cited more often, in a simulated setting."}),
    "airops": ("", {"zh": "AirOps（内容工具公司）的横截面数据", "en": "Cross-section data from AirOps, a content software company"}, "company", "",
               {"zh": "标题和提问重合一半以上的页面，被引用比例 20.1%，重合很少的页面 9.3%。只看了 ChatGPT。",
                "en": "Pages whose titles shared at least half the question's words were cited 20.1% of the time, against 9.3% for little overlap. ChatGPT only."}),
    "pitenin": ("Pitenin", {"zh": "2026 年", "en": "2026"}, "preprint", "https://arxiv.org/abs/2608.07069",
                {"zh": "在巴厘岛的商户里，标了价格的更常出现在 AI 的回答里。", "en": "Among businesses in Bali, those with listed prices appeared in AI answers more often."}),
    "growthmemo": ("", {"zh": "Growth Memo（只看到二手转述）", "en": "Growth Memo, seen second hand"}, "company", "",
                   {"zh": "44.2% 的引用出自页面前三成内容。只看了 ChatGPT。", "en": "44.2% of citations came from the first 30% of a page. ChatGPT only."}),
    "google_length": ("", {"zh": "Google 官方说明", "en": "Google documentation"}, "official", "",
                      {"zh": "不需要把内容切成小块，也没有理想的页面长度。", "en": "There is no need to cut content into small pieces, and no ideal page length."}),
})
REFS.update({
    "EVIDENCE_ACCESS_REACHABLE_V1": (("vendor_docs", "yes"),),
    "EVIDENCE_ACCESS_CDN_VERIFY_V1": (("vendor_docs", "yes"),),
    "EVIDENCE_ACCESS_SSR_V1": (("vendor_docs", "yes"),),
    "EVIDENCE_ACCESS_SITEMAP_V1": (("together", "indirect"),),
    "EVIDENCE_CORRECT_SOURCES_V1": (("together", "indirect"),),
    "EVIDENCE_TITLE_QUERY_MATCH_V1": (("wgc", "yes"), ("airops", "yes"), ("sageo", "indirect")),
    "EVIDENCE_PRICE_SPECS_COMPARISON_V1": (("wgc", "yes"), ("pitenin", "yes")),
    "EVIDENCE_ANSWER_FIRST_V1": (("growthmemo", "yes"), ("google_length", "no")),
})
# the robots card's opening line when the report's Quick check did not find every search crawler let in
WHAT_IS["zh"]["robots_plain"] = "robots.txt 是网站给爬虫看的一份清单，写着哪些地方可以进、哪些不可以。这个改动把 AI 搜索的爬虫单独列出来，写清它们可以访问。"
WHAT_IS["en"]["robots_plain"] = "robots.txt is the list a site shows crawlers, saying where they may and may not go. This change names the AI search crawlers in a group of their own and says they may visit."
UI["zh"]["file_for"] = "看改动内容：{target}"
UI["en"]["file_for"] = "See the change for {target}"
# a site's count adds up its pages' counts, so it is a number of citations rather than of answers
UI["zh"]["cited_times"] = "被引 {n} 次"
UI["en"]["cited_times"] = "cited {n} times"

