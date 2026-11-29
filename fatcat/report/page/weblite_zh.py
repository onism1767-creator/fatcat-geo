"""The Quick check's own sentences in Chinese.

The check writes its findings in English into the evidence bundle. The Chinese report (and the Chinese result
page in Web Lite, which ships this same file as weblite/zh.py) looks each sentence up here: fixed sentences in
the tables, sentences with numbers, addresses or names in them by pattern. A sentence that matches nothing is
shown in English as it is. Text quoted from the site (a tag, a header, an address) is never translated.
"""
from __future__ import annotations

import re

LABELS = {
    "Page loads normally": "页面能正常打开", "Redirects": "跳转", "Redirect type": "跳转类型",
    "Secure HTTPS connection": "HTTPS 安全连接", "Page type": "页面类型", "robots.txt available": "robots.txt 能读到",
    "robots.txt allows this page": "robots.txt 允许这个页面", "AI and search crawlers": "AI 和搜索爬虫",
    "Robots meta tags": "robots meta 标签", "X-Robots-Tag header": "X-Robots-Tag 响应头", "Search indexing": "搜索收录",
    "Snippet controls": "摘要控制", "Canonical URL": "canonical 网址", "Canonical in HTTP header": "HTTP 头里的 canonical",
    "Canonical consistency": "canonical 是否一致", "Redirect matches canonical": "跳转和 canonical 是否一致",
    "Sitemap": "sitemap", "Sitemap files readable": "sitemap 文件能否读取", "Page listed in sitemap": "页面在不在 sitemap 里",
    "Page title": "页面标题", "Meta description": "meta description", "Social preview tags": "社交预览标签",
    "Page language": "页面语言", "Mobile viewport": "移动端 viewport", "Structured data": "结构化数据",
    "Structured data syntax": "结构化数据语法", "Schema types": "Schema 类型", "Main heading": "主标题",
    "Readable page text": "可读的正文",
    "llms.txt": "llms.txt", "Browser access (CORS)": "浏览器访问（CORS）", "Cache headers": "缓存响应头",
    "Page size": "页面大小", "Rate limiting": "限流",
    "Structured data matches page text": "结构化数据和页面文字是否一致", "Question-and-answer blocks": "问答块",
    "Answer-friendly structure": "便于作答的结构", "Where the first answer appears": "第一个答案出现的位置",
    "Title and heading": "标题和主标题",
}

TEXT = {
    # what each check saw on the sample page
    "200 OK": "200 OK", "1 redirect": "1 次跳转", "Permanent (301)": "永久跳转（301）", "Yes": "是", "HTML": "HTML",
    "8 of 8 search crawlers allowed · 3 training opt-outs": "8 个搜索爬虫全部允许，3 个训练爬虫被禁止",
    "8 of 8 search crawlers allowed · 0 training opt-outs": "8 个搜索爬虫全部允许，没有禁止训练爬虫",
    "Readable, no conflicts": "能读到，没有冲突", "None": "没有", "No · blocked by a noindex tag": "否，被 noindex 标签挡住",
    "Yes · no noindex": "是，没有 noindex",
    "Declared, points to itself": "已声明，指向页面自己", "Consistent": "一致", "Found in robots.txt": "在 robots.txt 里找到",
    "1 of 3 files could not be checked": "3 个文件里有 1 个没法检查", "Found in products-1.xml": "在 products-1.xml 里找到",
    "Found": "有", "og:image missing": "缺少 og:image", "Not declared": "没有声明", "Valid": "有效",
    "Product, Organization": "Product、Organization", "2,518 characters": "2,518 个字符", "Not found": "没有找到",
    "Not applicable": "不适用", "All four found": "四个都有", "WebSite": "WebSite", "547 characters": "547 个字符",
    # the issues of the sample page
    "This page tells search engines not to index it.": "这个页面告诉搜索引擎不要收录它。",
    "A noindex instruction asks search systems not to include this page in their results. Google AI Overviews and AI Mode only use pages that are indexed.":
        "noindex 指令要求搜索系统不要把这个页面放进结果里。Google 的 AI Overviews 和 AI Mode 只使用已被收录的页面。",
    "Remove noindex if you want this page to be publicly discoverable.": "如果希望这个页面能被公开搜到，把 noindex 去掉。",
    "robots meta has no noindex · X-Robots-Tag has no noindex": "robots meta 里没有 noindex，X-Robots-Tag 里也没有 noindex",
    "Shared links have no preview image.": "分享出去的链接没有预览图。",
    "Social and messaging apps use og:image as the preview picture. This does not affect search indexing.":
        "社交和聊天应用用 og:image 当预览图。这不影响搜索收录。",
    "Add <meta property=\"og:image\" content=\"https://…\"> with an absolute image URL.": "加上 <meta property=\"og:image\" content=\"https://…\">，图片地址写完整的网址。",
    "og:image present with an absolute URL": "有 og:image，并且是完整的网址",
    "The page does not declare its language.": "页面没有声明自己的语言。",
    "The lang attribute tells browsers, screen readers and search systems which language the page is written in.":
        "lang 属性告诉浏览器、读屏软件和搜索系统这个页面是用哪种语言写的。",
    "Add lang=\"en\" to the <html> element.": "在 <html> 元素上加 lang=\"en\"。",
    "<html lang> present and a valid BCP 47 tag": "<html> 有 lang 属性，并且是合法的 BCP 47 标签",
    "Our request for one sitemap file was blocked before it reached the file. This does not mean search engines or AI crawlers are blocked.":
        "我们请求其中一个 sitemap 文件时被拦住了，没有读到文件。这不代表搜索引擎或 AI 爬虫也被拦住。",
    "Allow the user agent FatCatGEO-WebLite in your firewall, then re-run.": "在防火墙里放行我们的请求，然后重新检查。",
    # notes and signals of the sample page
    "Not found (404). This file is optional, so we do not treat this as a problem.": "没有找到（404）。这个文件不是必须的，所以不算问题。",
    "Browser scripts on other sites cannot read this page. This does not affect crawlers.": "其他网站上的浏览器脚本读不到这个页面。这不影响爬虫。",
    "No 429 responses during this check.": "这次检查里没有收到 429 响应。",
    "The product name, the description and the organization name in JSON-LD all appear in the visible text.":
        "JSON-LD 里的产品名、描述和机构名，在页面可见的文字里都能找到。",
    "2 question-and-answer pairs found, for example “What sizes does it come in?”": "找到 2 组问答，例如 “What sizes does it come in?”",
    "1 specification table, 1 bulleted list and 3 short paragraphs placed directly under headings.": "标题下面紧跟着 1 张规格表、1 个列表和 3 个短段落。",
    "The first direct answer starts at 0.7% of the main content, right under the main heading.": "第一个直接的答案出现在正文 0.7% 的位置，紧接在主标题下面。",
    "The title shares 3 words with the H1 (3000, acme, widget). The title is not a placeholder.": "页面标题和 H1 有 3 个词相同（3000、acme、widget）。标题不是占位词。",
    # limits
    "JavaScript is not executed. C02 describes the raw HTML only.": "不运行 JavaScript。可读正文这一项说的只是原始 HTML。",
    "One fixed user agent and egress region. Sites that vary by UA, IP or region may serve others different content.":
        "抓取用固定的浏览器身份和固定的出口地区。按身份、地址或地区返回不同内容的网站，给别人看到的可能不一样。",
    "No cookies and no consent handling. Main content may be hidden behind a banner.": "不带 cookie，也不处理同意弹窗。正文可能被弹窗挡住。",
    "Our fetcher can be blocked by a WAF. Affected checks show as Unable to test.": "我们的请求可能被防火墙拦住，受影响的检查显示为“没有完成”。",
    "One page per check. Results do not describe the whole site.": "一次只检查一个页面，结果不代表整个网站。",
    "Only a few sitemap files are read. Not found does not mean absent.": "只读取少数几个 sitemap 文件，没找到不等于没有。",
    "The crawler table follows operators' public docs and can lag behind their changes.": "爬虫用途表按各家运营方公开的文档整理，对方改了文档以后可能滞后。",
    "robots.txt states the site's wishes. We cannot verify whether a crawler obeys it.": "robots.txt 写的是网站的意愿，爬虫是否照做，我们验证不了。",
    "Heuristic signals are observations, not proven causes.": "启发式信号只是观察，没有被证明是原因。",
    "One fixed browser user agent and one egress region. Sites that vary by user agent, IP or region may serve crawlers different content.":
        "抓取用固定的浏览器身份和固定的出口地区。按身份、地址或地区返回不同内容的网站，给爬虫看到的可能不一样。",
    "Our fetcher can be blocked by a firewall. Affected checks show as Unable to test.": "我们的请求可能被防火墙拦住，受影响的检查显示为“没有完成”。",
    "Only a few sitemap files are read. When files were left unread and the page was not in the ones we opened, the sitemap lookup ends as Unable to test with \"No result\".":
        "只读取少数几个 sitemap 文件。还有文件没读、读过的里面又没有这个页面时，这一项记为“没有完成”。",
}

# What a check saw, where the sentence is ours and not text quoted from the site. Shown above the original.
OBS = {
    "TLSv1.3 · issuer DigiCert, Inc. · valid until 2027-03-06": "TLSv1.3，证书由 DigiCert, Inc. 签发，有效期到 2027-03-06。",
    "TLSv1.3 · issuer Example Trust CA · valid until 2027-03-01": "TLSv1.3，证书由 Example Trust CA 签发，有效期到 2027-03-01。",
    "GET https://www.mi.com/robots.txt → 200 (145 bytes).": "请求 https://www.mi.com/robots.txt，返回 200（145 字节）。",
    "GET https://www.acme.example/robots.txt → 200 OK (209 bytes)": "请求 https://www.acme.example/robots.txt，返回 200 OK（209 字节）。",
    "Group * (lines 3–9): Group * has no rule that matches this path.": "适用的是 * 这一组（第 3 到 9 行），这一组里没有规则匹配这个路径。",
    "Group * (lines 1–3) has no rule matching /products/widget": "适用的是 * 这一组（第 1 到 3 行），这一组里没有规则匹配 /products/widget。",
    "Search crawlers allowed: 8 of 8. No training opt-outs.": "8 个搜索爬虫全部允许，没有禁止训练爬虫。",
    "Search crawlers allowed: 8 of 8. Training opt-outs: Google-Extended, GPTBot, CCBot.": "8 个搜索爬虫全部允许。禁止了三个训练爬虫：Google-Extended、GPTBot、CCBot。",
    "1 robots meta tag: line 1 index, follow. No conflicting tags.": "有 1 个 robots meta 标签，在第 1 行，内容是 index, follow。没有互相冲突的标签。",
    "1 robots meta tag (line 42): noindex, follow. No conflicting tags.": "有 1 个 robots meta 标签，在第 42 行，内容是 noindex, follow。没有互相冲突的标签。",
    "No X-Robots-Tag headers.": "没有 X-Robots-Tag 响应头。",
    "No X-Robots-Tag header in the final response.": "最终的响应里没有 X-Robots-Tag 响应头。",
    "No noindex in the robots meta tags or the X-Robots-Tag header.": "robots meta 标签和 X-Robots-Tag 响应头里都没有 noindex。",
    "No nosnippet or max-snippet limit.": "没有 nosnippet，也没有 max-snippet 限制。",
    "No nosnippet or max-snippet directives.": "没有 nosnippet，也没有 max-snippet 指令。",
    'No Link: rel="canonical" header.': '响应头里没有 Link: rel="canonical"。',
    "Only the HTML canonical is declared. Nothing conflicts with it.": "只在 HTML 里声明了 canonical，没有和它冲突的声明。",
    "Final URL and canonical are both https://www.mi.com/us/": "最终网址和 canonical 都是 https://www.mi.com/us/",
    "Final URL and canonical are both https://www.acme.example/products/widget": "最终网址和 canonical 都是 https://www.acme.example/products/widget",
    "robots.txt names no sitemap, and /sitemap.xml answered HTTP 200 with something that is not a sitemap.": "robots.txt 里没有写 sitemap；/sitemap.xml 返回了 HTTP 200，但内容不是 sitemap。",
    "No sitemap was found, so its files were not checked.": "没有找到 sitemap，所以没有检查它的文件。",
    "sitemap_index.xml lists 12 files. We selected 3. products-1.xml and products-3.xml parsed without errors. products-2.xml returned HTTP 403 with a bot challenge.":
        "sitemap_index.xml 列了 12 个文件，我们选了 3 个。products-1.xml 和 products-3.xml 解析没有出错，products-2.xml 返回了 HTTP 403 和一个验证页面。",
    "Found og:title, og:type, og:image, og:url.": "找到了 og:title、og:type、og:image、og:url。",
    "Found og:title, og:type, og:url. Missing og:image.": "找到了 og:title、og:type、og:url，缺少 og:image。",
    "<html> has no lang attribute.": "<html> 没有 lang 属性。",
    "1 JSON-LD block (lines 1–1)": "有 1 段 JSON-LD，在第 1 行。",
    "1 JSON-LD block (lines 16–32)": "有 1 段 JSON-LD，在第 16 到 32 行。",
    "Parsed without errors.": "解析没有出错。",
    "Nodes: WebSite · @context schema.org.": "节点类型是 WebSite，@context 是 schema.org。",
    "@graph nodes: Product, Organization · @context https://schema.org": "@graph 里的节点是 Product 和 Organization，@context 是 https://schema.org。",
    "547 visible characters inside <main>. Threshold: 200.": "<main> 里有 547 个可见字符，门槛是 200 个。",
    "2,518 visible characters inside <main>. Threshold: 200.": "<main> 里有 2,518 个可见字符，门槛是 200 个。",
}

MORE = {
    # the one issue of the Xiaomi page
    "No sitemap was found.": "没有找到 sitemap。",
    "A sitemap helps search engines discover pages. It is a hint, not a requirement, and Google does not promise to use it.":
        "sitemap 帮助搜索引擎发现页面。它只是一个提示，不是必须的，Google 也不保证会用它。",
    "Publish a sitemap and name it in robots.txt with a Sitemap: line.": "发布一份 sitemap，并在 robots.txt 里用 Sitemap: 这一行写出它的地址。",
    "A sitemap is named in robots.txt or served at /sitemap.xml": "robots.txt 里写了 sitemap，或者 /sitemap.xml 能取到 sitemap",
    # its notes
    "The address answers 200 but returns a web page, not an llms.txt file. This file is optional.": "这个地址返回了 200，但内容是一个网页，不是 llms.txt 文件。这个文件不是必须的。",
    "cache-control: max-age=133 · no etag · no last-modified": "cache-control: max-age=133，没有 etag，也没有 last-modified。",
    "cache-control: public, max-age=300 · etag present · last-modified present": "cache-control: public, max-age=300，有 etag，也有 last-modified。",
    "14.6 KB transferred · 86.6 KB decoded": "传输了 14.6 KB，解压后是 86.6 KB。",
    "2.2 KB transferred · 5.3 KB decoded": "传输了 2.2 KB，解压后是 5.3 KB。",
    "en-US": "en-US",
    # what the service says when a firewall turns it away
    "Blocked by a firewall": "被防火墙拦住",
    "Our request was blocked before it reached the page. This does not tell us whether search or AI crawlers are blocked.":
        "我们的请求在到达页面之前被拦住了。这说明不了搜索爬虫或 AI 爬虫有没有被拦。",
    "The website, or a firewall in front of it, turned our request away. Other visitors and crawlers may be treated differently.":
        "网站或者它前面的防火墙把我们的请求挡了回来。别的访客和爬虫受到的对待可能不一样。",
    "Run the check again later. If it keeps failing, a firewall may be blocking requests like ours.":
        "过一会儿再检查一次。如果一直失败，可能是防火墙在拦我们这样的请求。",
}

HEADLINES = {
    "We found one important issue that could stop this page from appearing in search.": "我们查出一个重要问题，它可能让这个页面无法出现在搜索结果里。",
    "The page loads normally and we can read it. Start with the issue below.": "页面能正常打开，我们也读得到内容。先处理下面这个问题。",
}



# ---- every other sentence the service can say, fixed wording first
TEXT.update({
    # values
    "No redirects": "没有跳转", "No redirect": "没有跳转", "Redirect loop": "跳转绕成了圈", "Yes": "是", "No": "否", "None": "没有",
    "Available, but this page was served over http": "支持，但这个页面是用 http 给出的", "No valid HTTPS connection": "没有可用的 HTTPS 连接",
    "Not HTML": "不是 HTML", "Returns a web page instead of rules": "返回的是网页，不是规则", "Server error": "服务器错误",
    "No robots.txt, so nothing is restricted": "没有 robots.txt，所以没有任何限制",
    "No: disallowed for crawlers without their own group": "否：没有单独分组的爬虫不允许抓", "No: disallowed for all crawlers": "否：所有爬虫都不允许抓",
    "Conflicting": "互相矛盾", "Unrecognised directive": "有认不出的指令", "Readable, no conflicts": "能读到，没有冲突",
    "Yes: no noindex": "是，没有 noindex", "No: blocked by a noindex tag": "否，被 noindex 标签挡住", "No: blocked by a noindex header": "否，被 noindex 响应头挡住",
    "Declared in the HTTP header instead": "写在 HTTP 响应头里", "Not declared": "没有声明", "Cannot be read as a URL": "读不出网址",
    "Declared, points to itself": "已声明，指向页面自己", "Declared": "已声明", "Present but not valid": "有，但写法无效",
    "HTML and HTTP header disagree": "HTML 和响应头写的不一样", "Points to another domain": "指向了别的域名", "Consistent": "一致",
    "Not found": "没有找到", "Found in robots.txt": "在 robots.txt 里找到", "Found at /sitemap.xml": "在 /sitemap.xml 找到",
    "Not listed": "没有列出", "No result": "查询无结果", "Found": "有", "Missing": "没有", "Empty": "是空的", "All four found": "四个都有",
    "No block can be parsed": "一段也解析不了", "Valid": "有效", "Missing @type or @context": "缺 @type 或 @context", "Not applicable": "不适用",
    "200 OK": "200 OK", "HTML": "HTML",
    # cause labels and whose side
    "Blocked by a firewall": "被防火墙拦下", "Refused by the server": "服务器拒绝", "Network problem": "网络问题", "Timed out": "超时",
    "Redirect problem": "跳转问题", "Content could not be read": "内容读不了", "Our limit was reached": "到了我们的上限", "Not requested": "没有请求",
    "Our error": "我们的错误", "Address not accepted": "地址不接受",
    "This is about the address that was entered.": "问题出在填写的网址上。", "This comes from the website.": "这是网站那一边的原因。",
    "The website, or a firewall in front of it, turned our request away. Other visitors and crawlers may be treated differently.":
        "网站或它前面的防火墙拒绝了我们的请求。别的访客和爬虫可能不一样。",
    "This can come from the website, from the network between us, or from our own connection. One failed attempt does not tell which.":
        "原因可能在网站、中间的网络或我们这一端，一次失败分不出来。",
    "This is a limit or a fault on our side.": "这是我们这边的上限或故障。",
    # the error library
    "The text entered is not a web address we can read.": "填写的内容不是我们能读的网址。", "Enter a full address, for example https://example.com": "请填写完整的网址，例如 https://example.com",
    "Only http and https addresses on their standard ports can be checked.": "只能检查标准端口上的 http 和 https 网址。",
    "Enter the public http or https address of the page.": "请填写页面公开的 http 或 https 网址。",
    "The address points to a private or reserved network address, which we never fetch.": "这个网址指向内网或保留地址，我们不抓取这类地址。",
    "Enter the public address of the page.": "请填写页面的公开网址。",
    "Too many checks were started from this connection, or our queue is full.": "这个网络发起的检查太多，或者我们的队列满了。",
    "Wait for the time shown, then try again.": "按提示的时间等一会儿再试。",
    "This site was checked several times a moment ago. We limit how often we ask one site, so the latest stored result is shown.":
        "刚刚已经对这个网站检查过几次。我们限制对同一个网站的请求次数，所以显示最近一次的结果。",
    "Use the result shown, or check again in a few minutes.": "先看这次的结果，或者过几分钟再查。",
    "We could not find this domain. The name did not resolve to an address.": "找不到这个域名，域名解析不出地址。",
    "Check the spelling of the address, then run the check again.": "检查网址拼写，再查一次。",
    "The server did not accept our connection within 5 seconds.": "服务器 5 秒内没有接受我们的连接。",
    "The connection failed before we received a complete answer.": "还没收到完整的回应，连接就断了。",
    "Run the check again later.": "过一会儿再查一次。",
    "We could not set up a secure HTTPS connection.": "没能建立安全的 HTTPS 连接。",
    "Check that the certificate is valid for this host and has not expired.": "检查证书是否适用于这个域名、有没有过期。",
    "The server did not finish answering within 10 seconds.": "服务器 10 秒内没有回应完。",
    "The server refused our request. This may be aimed at automated requests like ours, so it does not prove the page is closed to search or AI crawlers.":
        "服务器拒绝了我们的请求。这可能只针对我们这类自动请求，不能说明搜索或 AI 爬虫也被拒绝。",
    "Open the response evidence to see what the server sent, then run the check again later.": "打开证据看服务器返回了什么，过一会儿再查。",
    "The server asked us to slow down (HTTP 429), so we stopped asking.": "服务器要求放慢（HTTP 429），我们就不再请求了。",
    "The server answered HTTP 503, which is often temporary or aimed at automated requests.": "服务器返回 HTTP 503，常常是暂时的，或针对自动请求。",
    "The redirects lead back to an address we had already visited.": "跳转又回到了访问过的地址。",
    "Fix the redirect rules so that the chain ends on one page.": "改好跳转规则，让跳转最后停在一个页面上。",
    "The address redirected more than 10 times, so we stopped.": "这个地址跳转超过 10 次，我们停下了。", "Shorten the redirect chain.": "减少跳转次数。",
    "A redirect pointed to an address we do not fetch (a private address, another protocol or a non-standard port).": "跳转指向了我们不抓取的地址（内网地址、别的协议或非标准端口）。",
    "Check where the redirect points.": "检查跳转指向哪里。",
    "The address returned something other than an HTML page.": "这个网址返回的不是 HTML 页面。", "Enter the address of a web page.": "请填写网页的网址。",
    "We received the page but could not decode its text.": "收到了页面，但解不出文字。", "Check that the page declares the character encoding it really uses.": "检查页面声明的字符编码和实际用的是否一致。",
    "The response was larger than we read. The result is based on the first part.": "回应比我们读取的上限大，结果只根据前面一部分。",
    "No action is needed. The evidence marks the response as cut.": "不用处理。证据里标明了回应被截断。",
    "We did not request this because an earlier request it depends on did not succeed.": "它依赖的前一个请求没有成功，所以没有请求。",
    "robots.txt is larger than 500 KiB. We read the first 500 KiB, the least a crawler must read.": "robots.txt 超过 500 KiB。我们读了前 500 KiB，这是爬虫至少要读的部分。",
    "Keep robots.txt under 500 KiB so that every crawler reads all of it.": "把 robots.txt 控制在 500 KiB 以内，让每个爬虫都能读完。",
    "The address of robots.txt returned something that is not a robots.txt file.": "robots.txt 的地址返回的不是 robots.txt 文件。",
    "Serve a plain-text robots.txt, or answer 404 if the site has none.": "返回纯文本的 robots.txt，没有的话返回 404。",
    "A sitemap file could not be read as sitemap XML.": "有一个 sitemap 文件不是有效的 sitemap XML。",
    "Make every sitemap file answer 200 with valid sitemap XML.": "让每个 sitemap 文件都返回 200 和有效的 sitemap XML。",
    "We read only part of this site's sitemap files. One check opens a few files and reads at most 10 MB or 50,000 addresses of each.":
        "我们只读了这个网站一部分 sitemap 文件。一次检查只打开几个文件，每个最多读 10 MB 或 50,000 个网址。",
    "Look the page up in your sitemap files yourself. The evidence names the files we opened.": "请自己在 sitemap 文件里查这个页面，证据里列出了我们打开过的文件。",
    "A JSON-LD block has a syntax error, so it cannot be read as structured data.": "有一段 JSON-LD 语法错误，读不成结构化数据。",
    "Fix the error at the line and column shown.": "按标出的行和列改正。",
    "The check reached its limit of 25 seconds or 25 requests, so we stopped fetching.": "到了 25 秒或 25 个请求的上限，停止抓取。",
    "Something went wrong on our side.": "我们这边出了问题。", "Run the check again. If it keeps failing, send us the scan ID.": "再查一次；一直失败的话，把扫描编号发给我们。",
    "We could not get the data this check needs.": "没能拿到这项检查需要的数据。",
    # observations without numbers in them
    "No response.": "没有回应。", "The redirect chain did not finish.": "跳转没有走完。", "The page was not received.": "没有收到页面。",
    "The page was received but its text could not be decoded.": "收到了页面，但解不出文字。",
    "No connection.": "没有连上。", "TLS handshake failed": "TLS 握手失败", "HTTPS connection established.": "HTTPS 连接建立了。",
    "The page was served over http and the https address could not be tested.": "页面是用 http 给出的，https 地址没能测试。",
    "No Content-Type header. The content starts like an HTML document.": "没有 Content-Type 响应头，内容开头像 HTML 文档。",
    "No Content-Type header, and the content does not look like HTML.": "没有 Content-Type 响应头，内容也不像 HTML。",
    "The address answers directly.": "这个地址直接返回页面。", "The address answers directly, without a redirect.": "这个地址直接返回页面，没有跳转。",
    "robots.txt was not requested.": "没有请求 robots.txt。", "robots.txt was not received, so its rules could not be read.": "没有收到 robots.txt，读不到它的规则。",
    "There is no robots.txt, so no rule restricts this page.": "没有 robots.txt，所以没有规则限制这个页面。",
    "robots.txt has no group for all user agents (*).": "robots.txt 里没有给所有爬虫（*）的分组。",
    "No nosnippet or max-snippet limit.": "没有 nosnippet，也没有 max-snippet 限制。",
    "The address returns a file that is not HTML, so there are no HTML tags to read.": "这个地址返回的不是 HTML 文件，没有可读的 HTML 标签。",
    "No canonical is declared, so there is nothing to compare.": "没有声明 canonical，没有可比较的。",
    "The canonical points to another domain. See the canonical consistency check.": "canonical 指向了别的域名，见 canonical 是否一致那一项。",
    "HTML and HTTP header declare the same canonical.": "HTML 和响应头声明的 canonical 一样。",
    "Only the HTML canonical is declared. Nothing conflicts with it.": "只在 HTML 里声明了 canonical，没有冲突。",
    "Only the HTTP header canonical is declared. Nothing conflicts with it.": "只在响应头里声明了 canonical，没有冲突。",
    "No Link: rel=\"canonical\" header.": "响应头里没有 Link: rel=\"canonical\"。",
    "No <link rel=\"canonical\"> in <head>.": "<head> 里没有 <link rel=\"canonical\">。",
    "The sitemap was not requested.": "没有请求 sitemap。", "No sitemap was found, so its files were not checked.": "没有找到 sitemap，所以没有检查它的文件。",
    "The page request did not finish, so its final address could not be looked up in the sitemap.": "页面请求没有完成，没法用最终地址去 sitemap 里查。",
    "The sitemap files we requested were not received, so the page could not be looked up.": "请求的 sitemap 文件没有收到，查不了这个页面。",
    "A sitemap file could not be read, and the page is not in the files that could. Fix the sitemap first, then check again.":
        "有一个 sitemap 文件读不了，能读的文件里没有这个页面。先修好 sitemap 再查。",
    "We read only part of the sitemap files and did not reach this page.": "只读了一部分 sitemap 文件，没有读到这个页面。",
    "The sitemap is split over more levels and files than one check reads, so we cannot say whether this page is listed.":
        "sitemap 分了很多层很多文件，超出一次检查读取的范围，没法确定这个页面在不在里面。",
    "Look the page up in your sitemap files yourself, or check a page whose sitemap file is named in robots.txt directly.":
        "请自己在 sitemap 里查，或检查一个在 robots.txt 里直接写明了 sitemap 的页面。",
    "We opened only some of this site's sitemap files and did not find the page in them, so we cannot say whether it is listed.":
        "只打开了这个网站的一部分 sitemap 文件，里面没有这个页面，所以不能确定它有没有被列出。",
    "Look the page up in your sitemap files yourself. The evidence names the files we opened and why we chose them.":
        "请自己在 sitemap 里查。证据里写了我们打开了哪些文件、为什么选它们。",
    "No <title> element.": "没有 <title> 元素。", "<title> is empty.": "<title> 是空的。", "No <meta name=\"description\">.": "没有 <meta name=\"description\">。",
    "The meta description is empty.": "meta description 是空的。", "No Open Graph tags found.": "没有找到 Open Graph 标签。",
    "<html> has no lang attribute.": "<html> 没有 lang 属性。", "<html lang=\"\"> is empty.": "<html lang=\"\"> 是空的。",
    "No <meta name=\"viewport\">.": "没有 <meta name=\"viewport\">。", "No <script type=\"application/ld+json\"> in the page.": "页面里没有 <script type=\"application/ld+json\">。",
    "No JSON-LD was found, so there is nothing to parse.": "没有找到 JSON-LD，没有可解析的。", "Parsed without errors.": "解析没有错误。",
    "No JSON-LD block could be parsed, so there are no nodes to inspect.": "没有一段 JSON-LD 能解析，没有可查看的内容。",
    "No <h1> element.": "没有 <h1> 元素。", "The <h1> has no text.": "<h1> 里没有文字。",
    # crawler rules and BING
    "No robots.txt rules apply.": "没有适用的 robots.txt 规则。", "Decided by the RFC 9309 parser. The deciding line could not be singled out.": "按 RFC 9309 的规则判断，指不出具体是哪一行。",
    "Bing: noarchive keeps the content out of Copilot answers and out of training Microsoft's generative AI models.": "Bing：noarchive 让内容不进入 Copilot 的回答，也不用于训练微软的生成式 AI 模型。",
    "Bing: nocache lets Copilot use only the URL, title and snippet.": "Bing：nocache 让 Copilot 只能使用网址、标题和摘要。",
    "The redirects did not lead to a file, which counts as unavailable, like a 4xx.": "跳转没有指向任何文件，按无法取得处理，和 4xx 一样。",
    # signals and notes
    "Not observed: the page's HTML was not available.": "没有观察：拿不到页面的 HTML。",
    "Not observed: no JSON-LD with a name, headline or description.": "没有观察：没有带名称、标题或描述的 JSON-LD。",
    "Fewer than two question-and-answer blocks were found.": "找到的问答内容不到两处。",
    "No short paragraph directly under a heading was found in the main content.": "正文里没有紧跟在标题下面的短段落。",
    "Not reported: the page has no <main> element, so the main content area is not known.": "不报告：页面没有 <main> 元素，分不出正文区域。",
    "Not observed: the page has no title.": "没有观察：页面没有标题。",
    "We did not request it in this check.": "这次检查没有请求它。", "Not observed: the page was not received.": "没有观察：没有收到页面。",
    "Not tested yet. When you run this test, your browser sends one request to the page to see whether scripts on other sites can read it. This does not affect crawlers.":
        "还没有测试。点测试后，你的浏览器会向页面发一个请求，看别的网站上的脚本能不能读到它。这和爬虫无关。",
    "The site sent no 429 responses during this check.": "检查过程中网站没有返回过 429。",
    "The address answers 200 with a web page where an llms.txt file would be. This file is optional.": "llms.txt 的地址返回了 200，但内容是网页。这个文件是可选的。",
    "The address returns robots.txt rules where an llms.txt file would be. This file is optional.": "llms.txt 的地址返回的是 robots.txt 规则。这个文件是可选的。",
    # notes on the group cards and crawler groups
    "Shown for reference. Many of these may not follow robots.txt.": "仅供参考，其中很多不一定遵守 robots.txt。",
    "Named in this robots.txt. We found no operator documentation, so no purpose is given.": "这个 robots.txt 里点了名，但找不到运营方的说明，所以不写用途。",
    # result page lines
    "We could not fetch this page.": "我们没能取到这个页面。", "We could not get the page.": "没能拿到页面。",
    "We could only complete part of this check.": "这次检查只完成了一部分。",
    "We found no issues in the checks we completed.": "完成的检查里没有发现问题。",
    "This describes the technical conditions we can observe. It does not predict whether an AI system will cite the page.": "这里说的是能观察到的技术条件，不预测 AI 会不会引用这个页面。",
    "Nothing we checked stops crawlers from reaching or indexing this page. The points below are smaller.": "我们查过的项目里，没有一项会阻止爬虫访问或收录这个页面。下面几处是小问题。",
    "This site was checked very recently, so this is the latest result.": "这个网站刚刚检查过，这是最近一次的结果。",
    "We are busy right now. Please try again in 1 minute.": "现在比较忙，请 1 分钟后再试。",
})
# limits, as the evidence bundle and the result page list them
TEXT.update({
    "The check does not run JavaScript, so the readable-text check describes the raw HTML only.": "检查不运行 JavaScript，可读正文这一项说的只是原始 HTML。",
    "The check uses one fixed browser user agent and one egress region. Sites that vary by user agent, IP or region may serve crawlers different content.":
        "抓取用固定的浏览器身份和固定的出口地区。按身份、地址或地区返回不同内容的网站，给爬虫看到的可能不一样。",
    "The check sends no cookies and does not handle consent banners, so main content may be hidden behind a banner.": "不带 cookie，也不处理同意弹窗，正文可能被弹窗挡住。",
    "A firewall can block our request. The checks it affects are shown as Could not be completed.": "防火墙可能拦下我们的请求，受影响的检查显示为“没有完成”。",
    "Each check covers one page, so the results do not describe the whole site.": "一次只检查一个页面，结果不代表整个网站。",
    "The check reads only a few sitemap files. When some files were left unread and the page was not in the ones we opened, the sitemap lookup shows No result.":
        "只读少数几个 sitemap 文件。还有文件没读、读过的里面又没有这个页面时，这一项显示“查询无结果”。",
    "The crawler table follows operators' public docs and can lag behind their changes.": "爬虫用途表按各家运营方公开的文档整理，对方改了文档以后可能滞后。",
    "robots.txt states the site's wishes. We cannot verify whether a crawler obeys it.": "robots.txt 写的是网站的意愿，爬虫是否照做，我们验证不了。",
    "Heuristic signals are observations and have not been proven to be causes.": "启发式信号只是观察，没有被证明是原因。",
})

# ---- titles, reasons, fixes and checks of every issue
TEXT.update({
    "This address returns an error instead of a page.": "这个网址返回错误，不是页面。",
    "Search engines and AI systems cannot use a page that answers with an error status.": "返回错误状态的页面，搜索引擎和 AI 用不了。",
    "If the page should exist, restore it or redirect this address to the right page.": "页面应该存在的话，恢复它，或者把这个地址跳转到正确的页面。",
    "Find and fix the server or application error behind this status.": "找出并修好造成这个状态的服务器或程序错误。",
    "The final HTTP status is 2xx": "最终的 HTTP 状态是 2xx",
    "The redirects never reach a page.": "跳转永远到不了页面。", "A redirect loop sends every visitor and every crawler in circles, so the page never loads.": "跳转绕圈会让访客和爬虫一直打转，页面永远打不开。",
    "The chain ends with a 2xx response": "跳转链以 2xx 回应结束",
    "We stop after 10 redirects, and so do most crawlers. The page behind them is never reached.": "跳转超过 10 次我们就停下，多数爬虫也一样，后面的页面到不了。",
    "Point the first address straight at the final one.": "让第一个地址直接指向最终地址。", "The chain has at most 3 redirects": "跳转最多 3 次",
    "Every redirect adds a request before the page loads. Long chains are slower for crawlers and easier to break.": "每次跳转都多一个请求。跳转链越长，爬虫越慢，也越容易出错。",
    "The address you entered redirects with a temporary redirect.": "你填的网址用的是临时跳转。",
    "Google reads a permanent redirect (301 or 308) as a strong signal that the target is the main address. A temporary redirect is a weak signal.": "Google 把永久跳转（301 或 308）当作目标是主地址的强信号，临时跳转只是弱信号。",
    "If the move is permanent, answer with 301 or 308.": "如果是永久搬迁，返回 301 或 308。", "The first redirect is 301 or 308": "第一次跳转是 301 或 308",
    "A secure HTTPS connection could not be set up.": "没能建立安全的 HTTPS 连接。",
    "Browsers warn visitors away from pages without a valid certificate, and crawlers cannot fetch them over HTTPS.": "没有有效证书的页面，浏览器会提醒访客离开，爬虫也没法用 HTTPS 抓取。",
    "Install a certificate that is valid for this host name and has not expired.": "安装适用于这个域名、没过期的证书。",
    "The HTTPS connection succeeds with a valid certificate": "用有效证书能建立 HTTPS 连接",
    "This site does not offer a working HTTPS connection.": "这个网站没有可用的 HTTPS 连接。",
    "Browsers mark http pages as not secure, and search engines prefer HTTPS addresses.": "浏览器把 http 页面标为不安全，搜索引擎更偏向 HTTPS 地址。",
    "Enable HTTPS with a valid certificate, then redirect http to https.": "用有效证书开启 HTTPS，再把 http 跳转到 https。",
    "This address returns a file that is not a web page.": "这个网址返回的文件不是网页。",
    "The page-level checks read HTML. They cannot run on other file types.": "页面检查读的是 HTML，别的文件类型做不了。",
    "Enter the address of an HTML page.": "请填写 HTML 页面的网址。", "Content-Type is text/html": "Content-Type 是 text/html",
    "The robots.txt address returns a web page instead of robots rules.": "robots.txt 地址返回的是网页，不是爬虫规则。",
    "Crawlers ignore lines they cannot read as rules, so this file restricts nothing. It usually means the address falls through to an error page that answers 200.":
        "爬虫会忽略读不成规则的内容，所以这个文件什么都限制不了。多半是这个地址落到了返回 200 的错误页上。",
    "Serve a plain-text robots.txt at /robots.txt, or answer 404 if you do not need one.": "在 /robots.txt 返回纯文本规则，不需要的话返回 404。",
    "robots.txt is plain text, or the address answers 404": "robots.txt 是纯文本，或地址返回 404",
    "robots.txt answers with a server error, although the page itself loads.": "页面能打开，robots.txt 却返回服务器错误。",
    "Under RFC 9309 a crawler that gets a server error for robots.txt must treat the whole site as disallowed until the file is reachable again.": "按 RFC 9309，爬虫遇到 robots.txt 的服务器错误时，要把整个网站当作不允许抓取，直到它恢复。",
    "Make /robots.txt answer 200 with your rules, or 404 if you have none.": "让 /robots.txt 返回 200 和你的规则，没有规则就返回 404。",
    "robots.txt answers 2xx or 4xx": "robots.txt 返回 2xx 或 4xx",
    "robots.txt blocks this page for every crawler it does not name.": "没有被点名的爬虫，robots.txt 都不让抓这个页面。",
    "robots.txt tells all crawlers not to fetch this page.": "robots.txt 让所有爬虫都不要抓这个页面。",
    "A crawler that follows robots.txt will not read this page, so search engines and AI search cannot use its content.": "遵守 robots.txt 的爬虫不会读这个页面，搜索引擎和 AI 搜索用不上它的内容。",
    "Remove or narrow the Disallow rule that covers this page.": "删掉或缩小挡住这个页面的 Disallow 规则。",
    "robots.txt allows this path for User-agent: *": "robots.txt 对 User-agent: * 允许这个路径",
    "robots.txt blocks Googlebot from this page.": "robots.txt 不让 Googlebot 抓这个页面。",
    "Googlebot cannot fetch this page, so it cannot enter Google Search. Google AI Overviews and AI Mode only use indexed pages.": "Googlebot 抓不到这个页面，它就进不了 Google 搜索。Google 的 AI Overviews 和 AI Mode 只用已收录的页面。",
    "The operators of these crawlers say that sites they may not crawl do not appear in the matching search or answers.": "这些爬虫的运营方说明：不让抓取的网站，不会出现在对应的搜索或回答里。",
    "Remove or narrow the Disallow rules for the crawlers you want to reach this page.": "对你希望能访问这个页面的爬虫，删掉或缩小 Disallow 规则。",
    "Every search and citation crawler in the table is allowed": "表里的搜索和引用爬虫都被允许",
    "The robots directives contradict each other.": "robots 指令互相矛盾。", "A robots directive is not one that search engines document.": "有一条搜索引擎文档里没有的 robots 指令。",
    "When directives conflict, search engines apply the most restrictive one, which may not be what you intended.": "指令矛盾时，搜索引擎按最严的那条执行，可能不是你想要的。",
    "Search engines ignore directives they do not know, so this one has no effect.": "搜索引擎会忽略不认识的指令，所以这条不起作用。",
    "Keep one clear set of directives for each crawler, spelled as documented.": "给每个爬虫只保留一套清楚、按文档拼写的指令。",
    "No conflicting or unrecognised robots directives": "没有矛盾或认不出的 robots 指令",
    "This page tells search engines not to index it.": "这个页面告诉搜索引擎不要收录它。",
    "A noindex instruction asks search systems not to include this page in their results. Google AI Overviews and AI Mode only use pages that are indexed.": "noindex 指令要求搜索系统不要把这个页面放进结果里。Google 的 AI Overviews 和 AI Mode 只使用已被收录的页面。",
    "Remove noindex if you want this page to be publicly discoverable.": "如果希望这个页面能被公开搜到，把 noindex 去掉。",
    "robots meta has no noindex and X-Robots-Tag has no noindex": "robots meta 和 X-Robots-Tag 里都没有 noindex",
    "This page tells search engines not to show any snippet of it.": "这个页面让搜索引擎不要显示它的任何摘要。",
    "Google applies nosnippet to AI Overviews and AI Mode as well: the content is not used as a direct input for them.": "Google 对 AI Overviews 和 AI Mode 也执行 nosnippet：内容不会直接用作它们的输入。",
    "Remove nosnippet or max-snippet:0 if you want search and AI results to quote this page.": "希望搜索和 AI 结果引用这个页面的话，去掉 nosnippet 或 max-snippet:0。",
    "No nosnippet and no max-snippet:0": "没有 nosnippet，也没有 max-snippet:0",
    "This page limits how much of its text search results may show.": "这个页面限制了搜索结果能显示的文字长度。",
    "A max-snippet limit caps the text that search results, including Google AI features, may quote from this page.": "max-snippet 限制了搜索结果（包括 Google 的 AI 功能）能从这个页面引用多少文字。",
    "Raise the limit, or use max-snippet:-1 for no limit, if longer quotes are fine.": "可以接受长引用的话，调高上限，或用 max-snippet:-1 表示不限。",
    "max-snippet is -1 or absent": "max-snippet 是 -1 或没有设置",
    "This page does not declare a canonical URL.": "这个页面没有声明 canonical 网址。",
    "A canonical URL tells search engines which address is the main one when the same content is reachable under several addresses. Without it they choose themselves.": "同一内容能用多个地址打开时，canonical 告诉搜索引擎哪个是主地址；没有的话由它们自己选。",
    "Add <link rel=\"canonical\" href=\"…\"> with the page's own absolute address to <head>.": "在 <head> 里加 <link rel=\"canonical\" href=\"…\">，写页面自己的完整地址。",
    "Exactly one canonical link in <head>": "<head> 里正好有一条 canonical",
    "This page declares more than one canonical URL.": "这个页面声明了不止一个 canonical 网址。",
    "Conflicting canonical links cancel each other out, so search engines may ignore all of them.": "互相冲突的 canonical 会互相抵消，搜索引擎可能全部忽略。",
    "Keep exactly one canonical link in <head>.": "<head> 里只保留一条 canonical。",
    "The canonical link does not contain a usable address.": "canonical 里没有可用的网址。",
    "Search engines cannot follow a canonical link that is empty or not an http(s) address.": "空的或不是 http(s) 地址的 canonical，搜索引擎用不了。",
    "Put the page's absolute https address in the href of the canonical link.": "在 canonical 的 href 里写页面完整的 https 地址。",
    "The canonical href resolves to an absolute http(s) URL": "canonical 的 href 能解析成完整的 http(s) 网址",
    "The Link header declares a canonical URL that cannot be used.": "Link 响应头声明的 canonical 用不了。",
    "A canonical in the HTTP header must be one absolute http(s) address.": "响应头里的 canonical 必须是一个完整的 http(s) 地址。",
    "Send one header of the form Link: <https://…>; rel=\"canonical\".": "只发一条 Link: <https://…>; rel=\"canonical\" 形式的响应头。",
    "One valid rel=\"canonical\" Link header, or none": "一条有效的 canonical 响应头，或者没有",
    "The page declares two different canonical URLs.": "页面声明了两个不同的 canonical 网址。",
    "The canonical in the HTML and the one in the HTTP header point to different addresses, so search engines cannot tell which one you mean.": "HTML 和响应头里的 canonical 指向不同地址，搜索引擎分不清你指哪个。",
    "Make both declarations point to the same address, or keep only one.": "让两处指向同一个地址，或只保留一处。", "HTML and HTTP canonical are the same URL": "HTML 和响应头的 canonical 是同一个网址",
    "The canonical URL points to a different domain.": "canonical 指向了另一个域名。",
    "This asks search engines to credit another site for this page. That is right for syndicated copies and wrong in most other cases.": "这等于让搜索引擎把这个页面算给别的网站。转载内容可以这样写，多数其他情况是错的。",
    "Check that this is intended. If not, point the canonical at this page's own address.": "确认是不是有意的；不是的话，指向页面自己的地址。",
    "The canonical is on this site, or the cross-domain canonical is intended": "canonical 在本网站，或跨域是有意的",
    "The canonical URL is not the address the page ends up at.": "canonical 和页面最终的地址不一样。",
    "The address visitors land on and the address the page calls canonical differ, which gives search engines two competing signals.": "访客到达的地址和页面声明的主地址不同，给了搜索引擎两个互相竞争的信号。",
    "Make the canonical match the final address, or redirect to the canonical address.": "让 canonical 和最终地址一致，或跳转到 canonical 地址。",
    "Final URL and canonical are the same": "最终网址和 canonical 一样",
    "No sitemap was found.": "没有找到 sitemap。", "A sitemap helps search engines discover pages. It is a hint, and Google does not promise to use it.": "sitemap 帮助搜索引擎发现页面。它只是一个提示，Google 也不保证会用它。",
    "Publish a sitemap and name it in robots.txt with a Sitemap: line.": "发布一份 sitemap，并在 robots.txt 里用 Sitemap: 一行写出它的地址。",
    "A sitemap is named in robots.txt or served at /sitemap.xml": "robots.txt 写明了 sitemap，或 /sitemap.xml 能打开",
    "A sitemap file returns an error or is not valid XML.": "有 sitemap 文件返回错误或不是有效的 XML。",
    "Search engines skip sitemap files they cannot fetch or parse, so the pages listed there lose that discovery hint.": "抓不到或解析不了的 sitemap 文件会被跳过，里面列的页面就少了这个提示。",
    "All inspected sitemap files parse without errors": "查看过的 sitemap 文件都能正常解析",
    "This page is not listed in the site's sitemap files.": "这个页面不在网站的 sitemap 里。",
    "Listing a page in the sitemap is a hint that helps search engines discover it. We read every sitemap file named in robots.txt and in the sitemap indexes, and the page is in none of them. A sitemap submitted only through a search console is not visible to us.":
        "把页面列进 sitemap 是帮助搜索引擎发现它的提示。robots.txt 和 sitemap 索引里写到的文件我们都读了，都没有这个页面。只在站长后台提交的 sitemap 我们看不到。",
    "Add this page's final address to your sitemap if it is missing.": "如果漏了，把这个页面的最终地址加进 sitemap。", "The page's address appears in a sitemap file": "页面地址出现在某个 sitemap 文件里",
    "This page has no title.": "这个页面没有标题。",
    "The title is the main line search results show for a page, and the first thing that tells a reader or a system what the page is about.": "标题是搜索结果里最主要的一行，也是读者和系统最先知道页面讲什么的地方。",
    "Add a <title> that names the page in a few words.": "加一个 <title>，用几个词说明页面内容。", "<title> exists and is not empty": "<title> 存在且不为空",
    "This page has no meta description.": "这个页面没有 meta description。",
    "Search engines often use the meta description as the snippet under the title. Without one they pick text from the page themselves.": "搜索引擎常用 meta description 作标题下的摘要；没有的话会自己从页面里挑。",
    "Add <meta name=\"description\" content=\"…\"> with one or two sentences about the page.": "加 <meta name=\"description\" content=\"…\">，用一两句话介绍页面。", "The meta description exists and is not empty": "meta description 存在且不为空",
    "Some social preview tags are missing.": "缺少部分社交预览标签。",
    "Social and messaging apps build link previews from these tags. This does not affect search indexing.": "社交和聊天软件用这些标签生成链接预览，对搜索收录没有影响。",
    "og:title, og:type, og:image and og:url are all present": "og:title、og:type、og:image、og:url 都有",
    "The page does not declare its language.": "页面没有声明语言。",
    "The lang attribute tells browsers, screen readers and search systems which language the page is written in.": "lang 属性告诉浏览器、读屏软件和搜索系统页面是什么语言。",
    "Add lang=\"en\" (or your language) to the <html> element.": "在 <html> 元素上加 lang=\"en\"（或你的语言）。", "<html lang> present and a valid BCP 47 tag": "<html lang> 存在且是有效的 BCP 47 标签",
    "The page's language tag is not valid.": "页面的语言标签无效。",
    "Language tags follow BCP 47, for example en, en-US or zh-Hans. Software ignores tags it cannot read.": "语言标签按 BCP 47 写，例如 en、en-US、zh-Hans。读不懂的标签会被忽略。",
    "Use a valid BCP 47 tag in the lang attribute.": "lang 属性用有效的 BCP 47 标签。", "<html lang> is a valid BCP 47 tag": "<html lang> 是有效的 BCP 47 标签",
    "The page has no mobile viewport setting.": "页面没有移动端 viewport 设置。",
    "Without a viewport tag phones render the page at desktop width and shrink it. Google crawls mostly as a phone.": "没有 viewport 标签时，手机会按电脑宽度显示再缩小。Google 主要按手机来抓取。",
    "Add <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"> to <head>.": "在 <head> 里加 <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">。",
    "<meta name=\"viewport\"> present": "有 <meta name=\"viewport\">",
    "No JSON-LD structured data was found.": "没有找到 JSON-LD 结构化数据。",
    "Structured data gives search systems explicit facts about the page. It is optional: Google says its AI features need no special markup.": "结构化数据把页面的事实明确告诉搜索系统。它是可选的：Google 说它的 AI 功能不需要特殊标记。",
    "If it fits the page, add schema.org JSON-LD that matches the visible content.": "适合的话，加一段和页面可见内容一致的 schema.org JSON-LD。", "At least one JSON-LD block is present": "至少有一段 JSON-LD",
    "None of the JSON-LD on this page can be read.": "这个页面的 JSON-LD 一段也读不了。", "Some JSON-LD on this page has a syntax error.": "这个页面有 JSON-LD 语法错误。",
    "A block with a JSON syntax error is discarded as a whole, so none of its facts are used.": "有语法错误的一段会整段丢弃，里面的事实都用不上。",
    "Fix the JSON at the reported line and column. A validator will confirm it.": "按报告的行和列修好 JSON，再用校验工具确认。", "Every JSON-LD block parses without errors": "每段 JSON-LD 都能解析",
    "Some structured data does not say what it describes.": "部分结构化数据没有说明描述的是什么。",
    "Without @type a node has no meaning, and without a schema.org @context its property names are not understood.": "没有 @type 的内容没有意义；没有 schema.org 的 @context，属性名读不懂。",
    "Give every node an @type, and set \"@context\": \"https://schema.org\".": "给每一段写上 @type，并设置 \"@context\": \"https://schema.org\"。", "Every node has @type and a schema.org @context": "每一段都有 @type 和 schema.org 的 @context",
    "This page has no main heading.": "这个页面没有主标题。",
    "The H1 is the visible headline of the page. It tells readers and systems what the content below is about.": "H1 是页面看得见的大标题，告诉读者和系统下面的内容讲什么。",
    "Add one <h1> that names the page's topic.": "加一个 <h1> 写明页面主题。", "An <h1> with text is present": "有带文字的 <h1>",
    "Very little readable text was found in the page source.": "网页源代码里几乎读不到文字。",
    "Little visible text was found in the raw HTML. Clients that do not run JavaScript may see an empty page.": "原始 HTML 里可见文字很少，不运行 JavaScript 的客户端看到的可能是空页面。",
    "Put the important content in the HTML the server sends, so that it does not depend on JavaScript.": "把重要内容直接放进服务器返回的 HTML 里，不要依赖 JavaScript。",
})


# what a gap in a pattern may hold: a count, one word (a file, a host, an address), or text up to the end of its sentence
_DIGITS = r"[0-9][0-9.,]*"
_WORD = r"\S+?"
_WITHIN = r"(?:(?![.!?] [A-Z“]).)+?"
_COUNTS = {"n", "k", "m", "a", "b", "i", "l", "s", "t", "p", "status", "size"}
_WORDS = {"name", "host", "url", "u", "ua", "ub", "proto"}


def _pattern(english: str, chinese: str) -> tuple[re.Pattern, str, int]:
    """'{n} redirects' -> a pattern; {x} stays as it is in the Chinese, {x_t} is translated first."""
    out, last = "", 0
    for match in re.finditer(r"\{(\w+)\}", english):
        name = match[1]
        if name.endswith("_t") or english[:match.start()][-1:] in ("“", '"', "("):
            gap = ".+?"  # quoted text, and parts that are translated on their own
        else:
            gap = _DIGITS if name in _COUNTS else _WORD if name in _WORDS else _WITHIN
        out += re.escape(english[last:match.start()]) + f"(?P<{name}>{gap})"
        last = match.end()
    fixed = len(re.sub(r"\{\w+\}", "", english))
    return re.compile(out + re.escape(english[last:]), re.S), chinese, fixed


PATTERNS: list[tuple[re.Pattern, str, int]] = [_pattern(e, c) for e, c in (
    ("{n} redirect", "{n} 次跳转"), ("{n} redirects", "{n} 次跳转"), ("More than {n} redirects", "超过 {n} 次跳转"),
    ("Permanent ({s})", "永久跳转（{s}）"), ("Temporary ({s})", "临时跳转（{s}）"),
    ("{k} of {n} search crawlers allowed, {m} training opt-outs", "{n} 个搜索爬虫允许 {k} 个，禁止训练爬虫 {m} 个"),
    ("{k} of {n} search crawlers allowed, {m} training opt-out", "{n} 个搜索爬虫允许 {k} 个，禁止训练爬虫 {m} 个"),
    ("{k} of {n} allowed", "{n} 个里允许 {k} 个"), ("{k} opted out, by the site's own choice", "{k} 个被网站自己禁止"),
    ("Snippets blocked ({x})", "不显示摘要（{x}）"), ("Snippet length limited ({x})", "限制摘要长度（{x}）"),
    ("{n} different canonical URLs", "{n} 个不同的 canonical 网址"), ("{n} file could not be read", "{n} 个文件读不了"), ("{n} files could not be read", "{n} 个文件读不了"),
    ("{a} of {b} files could not be checked", "{b} 个文件里有 {a} 个没法检查"), ("Found in {name}", "在 {name} 里找到"),
    ("{names} missing", "缺少 {names}"), ("{a} of {b} blocks have errors", "{b} 段里有 {a} 段有错"), ("{n} characters", "{n} 个字符"),
    ("Not a valid language tag: \"{x}\"", "不是有效的语言标签：“{x}”"),
    # observations
    ("HTTP {status}{label}. The page itself was not received.", "HTTP {status}{label}。没有收到页面本身。"),
    ("HTTP {status}, bot protection detected ({label})", "HTTP {status}，检测到反爬虫保护（{label}）"),
    ("HTTP {status}, bot protection detected ({label}), Retry-After: {r}", "HTTP {status}，检测到反爬虫保护（{label}），Retry-After: {r}"),
    ("HTTP {status}. The server said: “{said}”", "HTTP {status}。服务器说：“{said}”"),
    ("HTTP {status_text}", "HTTP {status_text}"),
    ("The page was served from {url}. A request to the https address answered HTTP {s} with a valid certificate.", "页面来自 {url}。请求 https 地址返回 HTTP {s}，证书有效。"),
    ("The page was served over http. https: {detail}", "页面是用 http 给出的。https：{detail}"),
    ("{proto}, issuer {issuer}, valid until {date}", "{proto}，签发者 {issuer}，有效期到 {date}"),
    ("content-type: {ct}", "content-type: {ct}"),
    ("The address answered HTTP {s}, so there is no page to describe.", "这个地址返回 HTTP {s}，没有可描述的页面。"),
    ("The address answered HTTP {s}, so page-level checks were not run.", "这个地址返回 HTTP {s}，页面检查没有运行。"),
    ("Group * ({span}): Line {n}: {rule}", "给所有爬虫的分组（{span}）：第 {n} 行：{rule}"),
    ("Matched group: User-agent: * ({span}). {reason_t}", "命中的分组：User-agent: *（{span}）。{reason_t}"),
    ("Line {n}: {text}", "第 {n} 行：{text}"), ("Group {label} has no rule that matches this path.", "分组 {label} 里没有匹配这个路径的规则。"),
    ("Search crawlers allowed: {k} of {n}.", "搜索爬虫：{n} 个里允许 {k} 个。"), ("Training opt-outs: {names}.", "禁止的训练爬虫：{names}。"),
    ("No training opt-outs.", "没有禁止训练爬虫。"), ("Also named in robots.txt, purpose not verified: {names}.", "robots.txt 里还点名了（用途未核实）：{names}。"),
    ("Disallowed: {names}.", "不允许：{names}。"),
    ("robots.txt blocks {n} search crawler from this page.", "robots.txt 不让 {n} 个搜索爬虫抓这个页面。"),
    ("robots.txt blocks {n} search crawlers from this page.", "robots.txt 不让 {n} 个搜索爬虫抓这个页面。"),
    ("A crawler without its own group in robots.txt follows the rules for *, and those disallow this page. Crawlers with their own group are not affected: {names}.",
     "robots.txt 里没有单独分组的爬虫按 * 的规则执行，而 * 不让抓这个页面。有单独分组的不受影响：{names}。"),
    ("GET {url} answered {status} ({size} bytes).", "请求 {url} 返回 {status}（{size} 字节）。"),
    ("GET {url} answered {status} ({size} bytes). Only the first 500 KiB were parsed.", "请求 {url} 返回 {status}（{size} 字节）。只解析了前 500 KiB。"),
    ("GET {url} answered {status}. The content is HTML.", "请求 {url} 返回 {status}，内容是 HTML。"),
    ("GET {url} answered {status}. {detail_t} Under RFC 9309 a crawler may then fetch any page.", "请求 {url} 返回 {status}。{detail_t}按 RFC 9309，这种情况下爬虫可以抓任何页面。"),
    ("GET {url} answered {status}. Under RFC 9309 a crawler may then fetch any page.", "请求 {url} 返回 {status}。按 RFC 9309，这种情况下爬虫可以抓任何页面。"),
    ("GET {url} answered {status} with something that is not a sitemap", "请求 {url} 返回 {status}，内容不是 sitemap"),
    ("GET {url} answered {status}", "请求 {url} 返回 {status}"), ("GET {url}", "请求 {url}"),
    ("HTTP {s} with {label}.", "HTTP {s}，{label}。"), ("HTTP {s}.", "HTTP {s}。"),
    ("GET {url} answered {status}.", "请求 {url} 返回 {status}。"), ("GET {url} answered None.", "请求 {url}，没有得到最终回应。"),
    ("GET {url}.", "请求 {url}。"), ("HTTP {status}, Retry-After: {r}", "HTTP {status}，Retry-After: {r}"),
    ("HTTP {status}, Retry-After: {r}.", "HTTP {status}，Retry-After: {r}。"), ("The server said: “{said}”", "服务器说：“{said}”"),
    ("HTTP {status}, bot protection detected ({label}).", "HTTP {status}，检测到反爬虫保护（{label}）。"),
    ("No robots meta tags.", "没有 robots meta 标签。"), ("No X-Robots-Tag headers.", "没有 X-Robots-Tag 响应头。"),
    ("No noindex in the robots meta tags or the X-Robots-Tag header.", "robots meta 标签和 X-Robots-Tag 响应头里都没有 noindex。"),
    ("No noindex in the X-Robots-Tag header.", "X-Robots-Tag 响应头里没有 noindex。"),
    ("{n} robots meta tag: {listing}. No conflicting tags.", "{n} 个 robots meta 标签：{listing}。没有互相矛盾的。"),
    ("{n} robots meta tags: {listing}. No conflicting tags.", "{n} 个 robots meta 标签：{listing}。没有互相矛盾的。"),
    ("{n} X-Robots-Tag header: {listing}. No conflicting tags.", "{n} 个 X-Robots-Tag 响应头：{listing}。没有互相矛盾的。"),
    ("{n} X-Robots-Tag headers: {listing}. No conflicting tags.", "{n} 个 X-Robots-Tag 响应头：{listing}。没有互相矛盾的。"),
    ("No <link rel=\"canonical\"> in <head>. The canonical is declared in the HTTP Link header: {url}", "<head> 里没有 canonical，写在 HTTP 的 Link 响应头里：{url}"),
    ("No <link rel=\"canonical\"> in <head>. One was found outside <head> (line {n}); browsers and search engines read canonical links only in the head.",
     "<head> 里没有 canonical。在 <head> 外面找到一个（第 {n} 行）；浏览器和搜索引擎只读 head 里的。"),
    ("HTML canonical: {ua}. HTTP Link canonical: {ub}.", "HTML 里的 canonical：{ua}。响应头里的：{ub}。"),
    ("Canonical: {ua}. Page: {ub}.", "canonical：{ua}。页面：{ub}。"), ("Final URL and canonical are both {u}", "最终网址和 canonical 都是 {u}"),
    ("Final URL: {ua}. Canonical: {ub}.", "最终网址：{ua}。canonical：{ub}。"), ("{markup} (resolves to {url})", "{markup}（解析为 {url}）"),
    ("robots.txt names no sitemap, and our request for /sitemap.xml did not succeed.", "robots.txt 里没有写 sitemap，请求 /sitemap.xml 也没有成功。"),
    ("robots.txt names no sitemap, and /sitemap.xml answered HTTP {s} with something that is not a sitemap.", "robots.txt 里没有写 sitemap；/sitemap.xml 返回了 HTTP {s}，但内容不是 sitemap。"),
    ("robots.txt names no sitemap, and /sitemap.xml answered HTTP {s}.", "robots.txt 里没有写 sitemap；/sitemap.xml 返回了 HTTP {s}。"),
    ("robots.txt names no sitemap, and /sitemap.xml is not a sitemap.", "robots.txt 里没有写 sitemap；/sitemap.xml 也不是 sitemap。"),
    ("Sitemap: {url} (+{n} more)", "Sitemap：{url}（另有 {n} 个）"), ("Sitemap: {url}", "Sitemap：{url}"),
    ("{n} sitemap file fetched and parsed without errors.", "{n} 个 sitemap 文件抓取、解析都没有问题。"),
    ("{n} sitemap files fetched and parsed without errors.", "{n} 个 sitemap 文件抓取、解析都没有问题。"),
    ("{n} file fetched and parsed without errors.", "{n} 个文件抓取、解析都没有问题。"), ("{n} files fetched and parsed without errors.", "{n} 个文件抓取、解析都没有问题。"),
    ("One file was larger than our limit; only its first part was read.", "有一个文件超过上限，只读了前一部分。"),
    ("This is the canonical address the page declares. The address we ended up at ({u}) is not listed itself.", "这是页面声明的 canonical 地址；最终到达的地址（{u}）本身没有列出。"),
    ("This is the address as entered. It redirects to {u}, which is not listed itself.", "这是填写的地址，它跳转到 {u}，那个地址本身没有列出。"),
    ("This sitemap file is not named in robots.txt.", "robots.txt 没有写这个 sitemap 文件。"),
    ("Found {found}. Missing {missing}.", "找到了 {found}，缺少 {missing}。"), ("Found {found}.", "找到了 {found}。"), ("Missing {missing}.", "缺少 {missing}。"),
    ("Add the missing tags, for example <meta property=\"{p}\" content=\"…\">.", "补上缺的标签，例如 <meta property=\"{p}\" content=\"…\">。"),
    ("{n} JSON-LD block ({spans})", "{n} 段 JSON-LD（{spans}）"), ("{n} JSON-LD blocks ({spans})", "{n} 段 JSON-LD（{spans}）"),
    ("Nodes: {types}. @context schema.org. Also present: {more}.", "内容类型：{types}。@context 是 schema.org。另有：{more}。"),
    ("Nodes: {types}. @context schema.org.", "内容类型：{types}。@context 是 schema.org。"),
    ("{n} visible characters inside <main>. Threshold: {t}.", "<main> 里有 {n} 个可见字符。门槛：{t}。"),
    ("{n} visible characters inside the role=\"main\" element. Threshold: {t}.", "role=\"main\" 元素里有 {n} 个可见字符。门槛：{t}。"),
    ("{n} visible characters inside <body> (the page has no <main> element). Threshold: {t}.", "<body> 里有 {n} 个可见字符（页面没有 <main>）。门槛：{t}。"),
    ("The text looks like a cookie or consent notice, which may be hiding the content.", "读到的文字像是 cookie 或同意提示，它可能挡住了正文。"),
    ("The page was larger than 5 MB; only the first 5 MB were read.", "页面超过 5 MB，只读了前 5 MB。"),
    ("At least {t} visible characters in the raw HTML", "原始 HTML 里至少有 {t} 个可见字符"),
    ("We could not get the page.", "没能拿到页面。"),
    # signals and notes
    ("{n} of {m} structured-data text fields were not found word for word in the visible text, for example {path}: “{v}”. Different wording is not a contradiction.",
     "{m} 个结构化数据文字字段里，有 {n} 个在可见文字里找不到原话，例如 {path}：“{v}”。说法不同不算矛盾。"),
    ("All {n} structured-data text fields (name, headline, description) appear in the visible text.", "{n} 个结构化数据文字字段（名称、标题、描述）在可见文字里都有。"),
    ("{t} tables, {l} lists and {p} short paragraphs placed directly under headings, inside the main content.", "正文里有 {t} 个表格、{l} 个列表，{p} 个短段落紧跟在标题下面。"),
    ("{t} table, {l} lists and {p} short paragraphs placed directly under headings, inside the main content.", "正文里有 {t} 个表格、{l} 个列表，{p} 个短段落紧跟在标题下面。"),
    ("{t} tables, {l} list and {p} short paragraphs placed directly under headings, inside the main content.", "正文里有 {t} 个表格、{l} 个列表，{p} 个短段落紧跟在标题下面。"),
    ("{t} tables, {l} lists and {p} short paragraph placed directly under headings, inside the main content.", "正文里有 {t} 个表格、{l} 个列表，{p} 个短段落紧跟在标题下面。"),
    ("The first short paragraph under a heading starts at {p}% of the main content.", "标题下第一个短段落从正文 {p}% 的位置开始。"),
    ("The title looks like a placeholder. {second_t}", "标题像是占位词。{second_t}"), ("The title is not a placeholder. {second_t}", "标题不是占位词。{second_t}"),
    ("It shares {n} words with the H1 ({w}).", "它和 H1 有 {n} 个相同的词（{w}）。"), ("It shares {n} word with the H1 ({w}).", "它和 H1 有 {n} 个相同的词（{w}）。"),
    ("It shares no words with the H1.", "它和 H1 没有相同的词。"), ("There is no H1 to compare it with.", "没有 H1 可以比较。"),
    ("Found {found}, for example “{x}”", "找到 {found}，例如“{x}”"),
    ("Could not be checked. {cause_t}: {meaning_t} ({code})", "没能检查。{cause_t}：{meaning_t}（{code}）"),
    ("Not found ({s}). This file is optional.", "没有找到（{s}）。这个文件是可选的。"),
    ("Found ({n} bytes). It starts with a Markdown title: “{t}”. This file is optional.", "找到了（{n} 字节），开头是 Markdown 标题：“{t}”。这个文件是可选的。"),
    ("Found ({n} bytes), but it does not start with a Markdown title as the llms.txt proposal describes. This file is optional.",
     "找到了（{n} 字节），但开头不是 llms.txt 提案要求的 Markdown 标题。这个文件是可选的。"),
    ("The address answers HTTP {s}. This file is optional.", "这个地址返回 HTTP {s}。这个文件是可选的。"),
    ("cache-control is {c}, with {etag} and {lm}.", "cache-control 是 {c}，{etag_t}，{lm_t}。"),
    ("cache-control is not set, with {etag} and {lm}.", "没有设置 cache-control，{etag_t}，{lm_t}。"),
    ("{a} KB transferred, {b} KB decoded.", "传输 {a} KB，解压后 {b} KB。"), ("{a} KB transferred, {b} KB decoded (cut at our 5 MB limit).", "传输 {a} KB，解压后 {b} KB（到 5 MB 上限截断）。"),
    ("HTTP 429 from {url}, Retry-After: {r}. We did not repeat the request.", "{url} 返回 HTTP 429，Retry-After: {r}。我们没有重复请求。"),
    ("HTTP 429 from {url}. We did not repeat the request.", "{url} 返回 HTTP 429。我们没有重复请求。"),
    # result page lines and firewall guidance
    ("We found {count_t} important issue that could stop this page from appearing in search.", "我们查出{count_t}个重要问题，它可能让这个页面无法出现在搜索结果里。"),
    ("We found {count_t} important issues that could stop this page from appearing in search.", "我们查出{count_t}个重要问题，它们可能让这个页面无法出现在搜索结果里。"),
    ("We found no blocking issues. {n} thing is worth reviewing.", "没有挡住爬虫的问题，有 {n} 处值得看看。"),
    ("We found no blocking issues. {n} things are worth reviewing.", "没有挡住爬虫的问题，有 {n} 处值得看看。"),
    ("We completed {k} of {n} checks. The rest are listed below, each with its reason.", "{n} 项检查完成了 {k} 项，其余的列在下面，每项都写了原因。"),
    ("{meaning_t} We could still complete {k} of {n} checks.", "{meaning_t}{n} 项检查里仍然完成了 {k} 项。"),
    ("{product} stopped our request. It can also stop AI crawlers on its own, whatever robots.txt says, and we cannot see how it is set. {check_t}",
     "{product} 拦下了我们的请求。不管 robots.txt 怎么写，它自己也可能拦 AI 爬虫，而它的设置我们看不到。{check_t}"),
    ("{product} stopped our request. {check_t}", "{product} 拦下了我们的请求。{check_t}"), ("A firewall stopped our request. {check_t}", "防火墙拦下了我们的请求。{check_t}"),
    ("You have reached the limit for now. Please try again in {m} minutes.", "暂时到了上限，请 {m} 分钟后再试。"),
    # connection and address details
    ("{host} resolves to a private or reserved address", "{host} 解析到内网或保留地址"),
    ("{host} resolves to a private or reserved address Target: {url}", "{host} 解析到内网或保留地址。目标：{url}"),
    ("{host} did not resolve ({why})", "{host} 解析不出地址（{why}）"),
    ("redirect target not allowed: {why_t}", "跳转目标不允许：{why_t}"),
    ("redirect target not allowed: {why_t} Target: {url}", "跳转目标不允许：{why_t}。目标：{url}"),
    ("address not allowed: {why_t}", "地址不允许：{why_t}"),
    ("redirects back to {url}", "又跳回 {url}"), ("{chain}, then redirects back to {url}", "{chain}，然后又跳回 {url}"),
    ("more than {n} redirects", "超过 {n} 次跳转"), ("no complete response within {n} seconds", "{n} 秒内没有完整的回应"),
    ("no connection within {n} seconds", "{n} 秒内没有连上"), ("connection failed: {x}", "连接失败：{x}"),
    ("scheme '{x}'", "协议 '{x}'"), ("port {n}", "端口 {n}"), ("Unexpected final status {s}.", "最终状态 {s} 不在预期之内。"),
    ("This address redirects more than {n} times.", "这个网址跳转超过 {n} 次。"),
    ("This address goes through {n} redirects before the page loads.", "这个网址要跳转 {n} 次，页面才打开。"),
    # robots directives, sentence by sentence
    ("{n} robots meta tag: {listing}.", "{n} 个 robots meta 标签：{listing}。"), ("{n} robots meta tags: {listing}.", "{n} 个 robots meta 标签：{listing}。"),
    ("{n} X-Robots-Tag header: {listing}.", "{n} 个 X-Robots-Tag 响应头：{listing}。"), ("{n} X-Robots-Tag headers: {listing}.", "{n} 个 X-Robots-Tag 响应头：{listing}。"),
    ("Found directives we do not recognise ({x}).", "有认不出的指令（{x}）。"), ("Found conflicting directives ({x}).", "有互相矛盾的指令（{x}）。"),
    # sitemap files and the lookup
    ("Inspected {n} file.", "查看了 {n} 个文件。"), ("Inspected {n} files.", "查看了 {n} 个文件。"),
    ("{n} file parsed without errors.", "{n} 个解析正常。"), ("{n} files parsed without errors.", "{n} 个解析正常。"),
    ("Not received: {listing_t}.", "没有收到：{listing_t}。"),
    ("{a} of {b} files could not be checked", "{b} 个文件里有 {a} 个没法检查"),
    ("{name}: {detail_t}", "{name}：{detail_t}"), ("{one_t}; {two_t}", "{one_t}；{two_t}"),
    ("root element is <{x}>, which is not a sitemap element", "根元素是 <{x}>，不是 sitemap 元素"),
    ("not well-formed XML ({x})", "XML 格式不对（{x}）"), ("gzip error: {x}", "gzip 解压出错：{x}"),
    ("HTTP {s} with {label}", "HTTP {s}，{label}"),
    ("Not found in the {scope_t}.", "在{scope_t}里没有找到。"), ("No result in the {scope_t}.", "在{scope_t}里没有查到。"),
    ("{n} sitemap file we inspected", "查看的 {n} 个 sitemap 文件"), ("{n} sitemap files we inspected", "查看的 {n} 个 sitemap 文件"),
    ("{n} sitemap file we inspected ({more_t})", "查看的 {n} 个 sitemap 文件（{more_t}）"),
    ("{n} sitemap files we inspected ({more_t})", "查看的 {n} 个 sitemap 文件（{more_t}）"),
    ("of {n} listed in the sitemap index", "sitemap 索引里一共列了 {n} 个"),
    ("of {n} listed in the {k} sitemap indexes we opened", "打开的 {k} 个 sitemap 索引里一共列了 {n} 个"),
    ("a sitemap index we opened lists {n} file, of which we read {k}", "打开的 sitemap 索引列了 {n} 个文件，我们读了 {k} 个"),
    ("a sitemap index we opened lists {n} files, of which we read {k}", "打开的 sitemap 索引列了 {n} 个文件，我们读了 {k} 个"),
    ("the {i} sitemap indexes we opened list {n} files, of which we read {k}", "打开的 {i} 个 sitemap 索引列了 {n} 个文件，我们读了 {k} 个"),
    ("the sitemap index lists further indexes, so more files exist than we read", "sitemap 索引里还套着索引，文件比我们读的多"),
    ("robots.txt names {n} sitemaps; we opened {k} of them.", "robots.txt 写了 {n} 个 sitemap，我们打开了 {k} 个。"),
    ("We read {n} sitemap index but did not reach a file that lists pages within our limit of files.", "读了 {n} 个 sitemap 索引，在文件数上限内没有读到列出页面的文件。"),
    ("We read {n} sitemap indexes but did not reach a file that lists pages within our limit of files.", "读了 {n} 个 sitemap 索引，在文件数上限内没有读到列出页面的文件。"),
    ("<loc>{u}</loc> {notes_t}", "<loc>{u}</loc> {notes_t}"),
    # structured data
    ("{n} node without a schema.org @context ({where}).", "{n} 段没有 schema.org 的 @context（{where}）。"),
    ("{n} nodes without a schema.org @context ({where}).", "{n} 段没有 schema.org 的 @context（{where}）。"),
    ("{n} node without @type ({where}).", "{n} 段没有 @type（{where}）。"), ("{n} nodes without @type ({where}).", "{n} 段没有 @type（{where}）。"),
    ("{msg} (block {b}, line {l}, column {c})", "{msg}（第 {b} 段，第 {l} 行，第 {c} 列）"),
)]
TEXT.update({
    "That is every sitemap file we know of for this site.": "这已经是我们知道的这个网站全部的 sitemap 文件。",
    "Other files could not be received.": "其他文件没有收到。", "No conflicting tags.": "没有互相矛盾的标签。",
    "IP literal": "直接写的 IP 地址", "IPv6 literal": "直接写的 IPv6 地址", "credentials in URL": "网址里带了账号密码",
    "a public domain name needs at least one dot": "公开的域名至少要有一个点", "empty host": "没有域名", "empty port": "端口是空的",
    "not http or https": "不是 http 或 https", "no scheme": "没有协议", "empty": "是空的",
    "whitespace, control character or backslash": "有空格、控制字符或反斜杠",
    "the server stopped answering": "服务器不再回应", "certificate has expired": "证书已过期", "certificate verification failed": "证书校验失败",
    "request or time budget of the scan is used up": "这次检查的请求数或时间用完了", "the scan ran out of time during this request": "这个请求进行时检查到了时间上限",
    "the file declares XML entities or external references, which we do not process": "文件里声明了 XML 实体或外部引用，我们不处理这类内容",
    "HTTP 429": "HTTP 429", "HTTP 503": "HTTP 503",
    "The content is HTML.": "内容是 HTML。", "Only the first 500 KiB were parsed.": "只解析了前 500 KiB。",
    "Under RFC 9309 a crawler may then fetch any page.": "按 RFC 9309，这种情况下爬虫可以抓任何页面。",
})

TEXT.update({
    "an etag": "有 etag", "no etag": "没有 etag", "a last-modified header": "有 last-modified", "no last-modified": "没有 last-modified",
    "one": "一", "two": "两", "three": "三", "four": "四", "five": "五",
    "Firewalls and hosting platforms often have a setting of their own for AI crawlers, separate from robots.txt. Ask whoever manages yours whether AI crawlers are allowed.":
        "防火墙和托管平台常常有自己的 AI 爬虫开关，和 robots.txt 无关。请问管理的人，AI 爬虫是否放行。",
    "In the Cloudflare dashboard, open Security > Settings, filter by \"Bot traffic\" and look at \"AI Crawler and Agent access policies\" (called \"Block AI bots\" until mid 2026). It sets whether AI crawlers for search, agents and training are blocked.":
        "在 Cloudflare 后台打开 Security > Settings，按 \"Bot traffic\" 筛选，看 \"AI Crawler and Agent access policies\"（2026 年年中以前叫 \"Block AI bots\"）。它决定是否拦截搜索、代理和训练类的 AI 爬虫。",
    "If the Bot Control managed rule group is in use, its rule \"CategoryAI\" blocks AI bots by default, verified or not. Look at the rules of the web ACL in front of the site.":
        "如果启用了 Bot Control 托管规则组，其中的 \"CategoryAI\" 规则默认拦截 AI 爬虫，不管是否经过验证。请查看网站前面 web ACL 的规则。",
    "Akamai groups AI crawlers under a bot category named \"Artificial Intelligence (AI) Bots\". Ask whoever manages your Akamai security policy which action applies to that category.":
        "Akamai 把 AI 爬虫归在 \"Artificial Intelligence (AI) Bots\" 这一类。请问管理 Akamai 安全策略的人，这一类现在怎么处理。",
    "In the DataDome dashboard, open \"Agentic Trust\" > \"Access Control\". Crawlers that collect data for AI training are generally blocked by default there.":
        "在 DataDome 后台打开 \"Agentic Trust\" > \"Access Control\"。为 AI 训练收集数据的爬虫一般默认被拦。",
    "In the HUMAN console, look at the \"Known bots & Crawlers\" policy rules and at \"AI Agents Permissions\". They set which crawlers and AI agents are allowed.":
        "在 HUMAN 后台查看 \"Known bots & Crawlers\" 策略和 \"AI Agents Permissions\"，它们决定放行哪些爬虫和 AI 代理。",
    "In Website Settings > Security, look at \"Bot Access Control\". Imperva classifies crawlers used for AI training as the client type \"AIBot\".":
        "在 Website Settings > Security 里查看 \"Bot Access Control\"。Imperva 把用于 AI 训练的爬虫归为 \"AIBot\" 类型。",
})

# the most specific pattern first: the one with the most fixed words
PATTERNS.sort(key=lambda item: -item[2])


def _fixed(text: str) -> str | None:
    return LABELS.get(text) or TEXT.get(text) or MORE.get(text) or HEADLINES.get(text) or OBS.get(text)


def _english(text: str) -> bool:
    return bool(re.search(r"[A-Za-z]{3,} [A-Za-z]{2,}", text))


def _one(text: str, depth: int) -> str | None:
    found = _fixed(text)
    if found:
        return found
    for pattern, chinese, _ in PATTERNS:
        match = pattern.fullmatch(text)
        if not match:
            continue
        groups = match.groupdict()
        for name in re.findall(r"\{(\w+_t)\}", chinese):
            value = groups.get(name if name in groups else name[:-2], "")
            done = _translate(value, depth + 1) if depth < 8 else value
            if done == value and _english(value):
                break  # a part we cannot put into Chinese: this pattern is not the right one
            groups[name] = done
        else:
            return re.sub(r"\{(\w+)\}", lambda m, found=groups: found.get(m[1], m[0]), chinese)
    return None


# where one of our sentences ends and the next begins (observations are often two or three sentences)
_BREAK = re.compile(r"(?<=[.!?”])\s+(?=\S)")


def _translate(text: str, depth: int) -> str:
    found = _one(text, depth)
    if found:
        return found
    parts = _BREAK.split(text)
    if len(parts) > 1:
        # try ever longer runs of sentences, so a two-sentence entry is found before its halves
        out, i = [], 0
        while i < len(parts):
            for j in range(len(parts), i, -1):
                hit = _one(" ".join(parts[i:j]), depth)
                if hit:
                    out.append(hit)
                    i = j
                    break
            else:
                return text  # one sentence we do not know: keep the whole in English rather than mix
        return "".join(out)
    return text


def translate(text: str) -> str:
    """The Chinese for one of the service's sentences; anything it does not know comes back unchanged."""
    return _translate(text, 0) if text else ""
