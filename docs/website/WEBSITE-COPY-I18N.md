# WEBSITE-COPY-I18N — ตารางแปลหน้าเว็บ AXIS (TH / EN / ZH 简体)

> **สถานะเอกสาร:** ไฟล์แปลสำหรับ frontend ฝังสคริปต์สลับภาษา — ยังไม่ใช่หน้าเว็บที่เผยแพร่ และห้ามแก้หน้าเว็บจริงจากไฟล์นี้โดยตรงในขั้นนี้
> **ผู้ทำ:** เสก (`@content-creator-sek`) · **ผู้ตรวจรอบสร้างจริง:** CEO (ครบทุกส่วน) + `@legal-tulya` (ประโยคเสี่ยงด้านคำอ้าง) แยกจากผู้แปล
> **ต้นฉบับที่ยึด:** `docs/website/WEBSITE-COPY.md` (sha256 5dba18c0…) + `website/index.html` ชุดปัจจุบัน (2585b5cb… — ข้อความ Stage/aria/live/eyebrow/code caption/cta-final ที่เพิ่มภายหลัง COPY) + `docs/website/WEBSITE-CLAIMS-GUARDRAIL.md` (30e5901d… ขอบเขตคำอ้าง)
> **วันที่:** 2026-12-11

## กติกา

1. **ความถูกต้องเชิงข้อเท็จจริง/สถานะ เหนือความสละสลวย** — ห้ามตัด qualifier (เงื่อนไขกำกับ) ของคำอ้างมีเงื่อนไขตาม guardrail; พื้นที่ไม่พอให้ตัดทั้งประโยค ไม่ใช่ตัดเงื่อนไข
2. **สูตรบังคับสถานะ:** “ยังไม่ผ่าน” → EN `not yet passed` / ZH `尚未通过` เท่านั้น ห้ามใช้ `pending completion` / `即将完成` ที่อ่านว่าผ่านแล้ว; “ยังไม่เผยแพร่” → `not yet published` / `尚未发布` ทุกภาษา; “ผู้ให้บริการรายเดียว (1 vendor)” คงขอบเขต 1 รายทุกภาษา
3. **FIGCAPTION บังคับครบ** ทั้ง 3 ภาษา: เป็นภาพประกอบ ไม่ใช่หน้าจอแอปจริงหรือผลการรันจริง (คีย์ `stage.figcaption`)
4. **ห้ามเติมคำสรรเสริญ/ตัวเลข/ข้อเสนอขายใหม่** ที่ไม่มีในต้นฉบับไทย; EN ใช้ประโยคสั้นแบบ tech docs; ZH ใช้简体ตลอด เว้นวรรค/เครื่องหมายวรรคตามหลักทั่วไป
5. คีย์ที่ขึ้นต้น `controls.theme.` / `controls.language.` เป็น **ค่าชั่วคราว (PROVISIONAL)** — UI-SPEC-V2 บรรทัด 32 ระบุว่าไม่มีปุ่มสลับธีมในรอบนั้น และยังไม่มีสเปกป้ายคอนโทรลภาษาที่ล็อกแล้ว ป้ายด้านล่างเป็นข้อเสนอสั้น 3 ภาษาให้สเปก UI รอบถัดไปล็อกซ้ำ/แก้ได้ (frontend ฝังไปใช้ก่อนได้ แต่ห้ามถือเป็นข้อตกลงถาวร)
6. `hero.title` เป็น H1 ภาษาอังกฤษต้นฉบับในเว็บปัจจุบัน คงรูปเดิมทุกภาษา (TH/ZH ใช้ข้อความเดียวกัน) — หาก UI สเปกต้องการ H1 แปลจริง ต้องอนุมัติแยก

## คำที่ห้ามแปล / คงรูปทุกภาษา

| คำ/รูปแบบ | เหตุผล |
|:--|:--|
| คำสั่งและ flag: `solocorp`, `solocorp draft --title … --topic … --audience …`, `pipx install ./solocorp-0.1.0-py3-none-any.whl`, `sha256sum`, `verify.sh`, `exit 1` | โค้ดที่ผู้ใช้ต้องพิมพ์ตรง ๆ; ค่า `--title/--topic/--audience` ในตัวอย่างเป็นข้อมูลผู้ใช้ตัวอย่าง คงข้อความไทยเดิมเป็น literal ในคำสั่ง (ดู §จุดกำกวม ข้อ 3) |
| พาธและชื่อไฟล์: `solocorp-0.1.0-py3-none-any.whl`, `SHA256SUMS`, `provider.credentials.json`, `docs/STATUS.md`, `docs/rung1/OUTSIDER-KIT.md`, `QUICKSTART.md`, `docs/prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md`, `/modules`, โฟลเดอร์ `Releases (v0.1.0-rung1)` | ตัวชี้เป้าไฟล์จริง |
| `SHA-256`, `SHA256SUMS`, `127.0.0.1`, `http://127.0.0.1:8766`, `Python 3.10+`, `pipx`, `0600`, ตัวเลขทุกตัว (1 vendor, 10 คน, D3/D4, E1, v0.1.0), `human_review_required: true`, `unknown`, `loopback` ในฐานะศัพท์เทคนิคที่อธิบายแล้วในต้นฉบับ | ขอบเขตข้อเท็จจริงที่วัด/ตรวจซ้ำได้ |
| ชื่อเฉพาะ: `AXIS`, `SoloCorp`, `Pre-release`, `Local-first`, `Central Bus`, `Content Creator`, `Modules`, `Settings`, `MCP hub`, `CEO/Core MCP`, `department MCP`, `fake MCP client`, `evidence bundle`, `manifest`, `artifact`, `usage`, `provider`, `maxplus.ai`, `deepseek-v4-flash`, `/chat/completions`, `/responses`, `operational run`, `placeholder`, `scaffold` (ใน EN/ZH ใช้ทับศัพท์อังกฤษเหล่านี้ตามต้นฉบับและอธิบายด้วยคำอธิบายภาษาเป้าหมายเมื่อต้นฉบับมีคำอธิบายไทยกำกับ) | ชื่อเฉพาะ/ศัพท์ระบบ |

## ตารางแปล (key | TH | EN | ZH | ที่มา)

| key | TH (ต้นฉบับตรงหน้าเว็บ) | EN | ZH (简体) | ที่มา |
|:--|:--|:--|:--|:--|
| `meta.title` | AXIS — Draft (ยังไม่เผยแพร่) | AXIS — Draft (not yet published) | AXIS — 草稿（尚未发布） | index L8 |
| `meta.description` | AXIS — Draft ยังไม่เผยแพร่ · Pre-release · Local-first · รันบนเครื่องของคุณ (127.0.0.1) | AXIS — Draft, not yet published · Pre-release · Local-first · Runs on your machine (127.0.0.1) | AXIS — 草稿，尚未发布 · 预发布 · 本地优先 · 在您的电脑上运行 (127.0.0.1) | index L7 |
| `a11y.skipLink` | ข้ามไปที่เนื้อหา | Skip to content | 跳转到内容 | index L13 |
| `draft.banner` | Draft — ยังไม่เผยแพร่ · หน้านี้ดูบนเครื่องของคุณเท่านั้น (127.0.0.1) และยังไม่ใช่หน้าเว็บที่เผยแพร่จริง | Draft — not yet published · This page is viewable only on your machine (127.0.0.1) and is not yet a published web page | 草稿 — 尚未发布 · 本页仅可在您的电脑上查看 (127.0.0.1)，尚不是正式发布的网页 | index L15 |
| `brand.ariaBackToTop` | AXIS — กลับไปด้านบนของหน้า | AXIS — back to top of page | AXIS — 返回页面顶部 | index L19 |
| `nav.ariaMain` | เมนูหลัก | Main menu | 主菜单 | index L24 |
| `nav.menuButtonSr` | เมนูนำทาง | Navigation menu | 导航菜单 | index L25-28 |
| `copy.ariaCopy` | คัดลอกคำสั่ง | Copy command | 复制命令 | index L78,126,222 |
| `live.copied` | คัดลอกแล้ว | Copied | 已复制 | index JS L415 |
| `live.copyFallback` | คัดลอกอัตโนมัติไม่ได้ เลือกข้อความในบล็อกไว้ให้แล้ว | Automatic copy failed. The text in the block is selected for you. | 无法自动复制。已为您选中代码块中的文本。 | index JS L406 |
| `nav.brand` | AXIS | AXIS | AXIS | COPY §1; index L21 |
| `nav.badgePreRelease` | Pre-release | Pre-release | 预发布 | COPY §1; index L22 (คงรูป) |
| `nav.what` | AXIS คืออะไร | What is AXIS | AXIS 是什么 | COPY §1; index L30 |
| `nav.how` | ทำงานอย่างไร | How it works | 如何工作 | COPY §1; index L31 |
| `nav.who` | สำหรับใคร | Who it is for | 适用人群 | COPY §1; index L32 |
| `nav.status` | สถานะปัจจุบัน | Current status | 当前状态 | COPY §1; index L33 |
| `nav.faq` | คำถามที่พบบ่อย | FAQ | 常见问题 | COPY §1; index L34 |
| `nav.getStarted` | เริ่มต้นใช้งาน | Get started | 入门指南 | COPY §1; index L35 |
| `hero.pill` | Pre-release · Local-first · รันบนเครื่องคุณ (127.0.0.1) | Pre-release · Local-first · Runs on your machine (127.0.0.1) | 预发布 · 本地优先 · 在您的电脑上运行 (127.0.0.1) | COPY §2; index L46 |
| `hero.title` | One Axis, Multiple Identities. | One Axis, Multiple Identities. | One Axis, Multiple Identities. | COPY §2; index L47 (H1 อังกฤษต้นฉบับ คงรูปทุกภาษา) |
| `hero.lead` | โปรแกรมบนเครื่องของคุณที่จำลอง “องค์กร” ของเอเจนต์ AI — บรีฟงานครั้งเดียว งานมีเจ้าของเป็นแผนก และส่งกลับมาเป็นไฟล์จริงที่ตรวจซ้ำได้ | A program on your machine that simulates an “organization” of AI agents — brief a task once, a department owns the work, and a real, re-checkable file comes back. | 在您电脑上运行的程序，它模拟 AI 智能体的“组织”——您只需简报一次任务，由部门负责该工作，并返回可复核的真实文件。 | COPY §2; index L48 |
| `hero.cta.primary` | เริ่มต้นใช้งาน | Get started | 开始使用 | COPY §2; index L50 |
| `hero.cta.statusLink` | อ่านสถานะจริงและข้อจำกัด | Read the actual status and limitations | 查看实际状态与限制 | COPY §2; index L51 |
| `hero.codeCaption` | ดาวน์โหลด `solocorp-0.1.0-py3-none-any.whl` จาก Releases (v0.1.0-rung1) พร้อม `SHA256SUMS` ไว้ในโฟลเดอร์ปัจจุบัน และตรวจด้วย `sha256sum` เทียบ `SHA256SUMS` ก่อนติดตั้ง — ต้องมี Python 3.10+, `pipx` และอินเทอร์เน็ตตอนติดตั้ง (ดูขั้นตอนในส่วนเริ่มต้นใช้งาน) | Download `solocorp-0.1.0-py3-none-any.whl` from Releases (v0.1.0-rung1) together with `SHA256SUMS` into the current folder, and check it with `sha256sum` against `SHA256SUMS` before installing — Python 3.10+, `pipx`, and an internet connection are required for installation (see the steps in Get started). | 从 Releases (v0.1.0-rung1) 下载 `solocorp-0.1.0-py3-none-any.whl` 和 `SHA256SUMS` 到当前文件夹，并在安装前用 `sha256sum` 对照 `SHA256SUMS` 校验——安装需要 Python 3.10+、`pipx` 和互联网连接（见“入门指南”中的步骤）。 | index L81 |
| `stage.step1.title` | บรีฟงาน | Brief the task | 简报任务 | index L57 |
| `stage.step1.text` | บรีฟงานครั้งเดียว | Brief the task once | 只需简报一次任务 | index L58 |
| `stage.step2.title` | ไฟล์จริง + SHA-256 | Real file + SHA-256 | 真实文件 + SHA-256 | index L63 |
| `stage.step2.text` | คำสั่งจะคืนที่อยู่ไฟล์ (path) และค่า SHA-256 ของไฟล์ร่างแรก | The command returns the file path and the SHA-256 value of the first draft file. | 该命令将返回文件路径以及第一个草稿文件的 SHA-256 值。 | index L64 |
| `stage.step3.title` | ให้คนรีวิว | Send for human review | 交给人工审核 | index L69 |
| `stage.step3.text` | ไฟล์นี้เป็นโครงร่างที่ต้องให้คนเติม/รีวิวก่อนใช้ และระบุ `human_review_required: true` | This file is a scaffold that a person must complete/review before use, and it states `human_review_required: true`. | 此文件是框架稿，必须由人工补充/审核后才能使用，并标注 `human_review_required: true`。 | index L70 |
| `stage.figcaption` | ตัวอย่างขั้นตอนการทำงานของ AXIS — ภาพประกอบ ไม่ใช่หน้าจอแอปจริงหรือผลการรันจริง | Example of how AXIS works — illustration only, not a real app screen or a real run result. | AXIS 工作流程示例——仅为示意图，不是真实的应用界面或真实运行结果。 | index L73 |
| `what.eyebrow` | ภาพรวม | Overview | 概览 | index L88 |
| `what.title` | AXIS คืออะไร | What is AXIS | AXIS 是什么 | COPY §3; index L89 |
| `what.card1.title` | งานทุกชิ้นมีเจ้าของชัดเจน | Every task has a clear owner | 每项任务都有明确负责人 | COPY §3; index L93 |
| `what.card1.body` | AXIS ออกแบบให้ทุกงานมีหัวหน้าแผนกเป็นเจ้าของผลลัพธ์ และผู้เชี่ยวชาญเป็นผู้ลงมือ การส่งต่องานมีโครงสร้างและบันทึกไว้ คำสั่งและสถานะวิ่งระหว่างหัวหน้าแผนก ส่วนไฟล์และข้อมูลวิ่งผ่าน Central Bus (ช่องทางกลางของระบบ) | AXIS is designed so that a department head owns the outcome of every task and a specialist does the work. Handoffs are structured and recorded. Commands and status flow between department heads, while files and data flow through the Central Bus (the system's central channel). | AXIS 的设计是：每项工作由部门负责人对成果负责，由专家执行；交接有结构化记录。命令和状态在部门负责人之间流转，文件和数据则通过 Central Bus（系统的中央通道）流转。 | COPY §3; index L94 |
| `what.card2.title` | รันบนเครื่องคุณ ใช้ key ของคุณ | Runs on your machine, uses your key | 在您的电脑上运行，使用您的密钥 | COPY §3; index L98 |
| `what.card2.body` | แอปทำงานบนเครื่องของคุณเองและผูกกับ loopback เป็นค่าเริ่มต้น — ไม่ต้องพึ่งคลาวด์ของเราในการรันแอป คุณตั้งค่า provider (ผู้ให้บริการโมเดล AI) และใส่ API key ของคุณเองในหน้า Settings — แอปจะไม่สลับไปใช้โมเดลอื่นเองโดยที่คุณไม่ได้ตั้งค่าไว้ | The app runs on your own machine and binds to loopback by default — it does not need our cloud to run the app. You set up the provider (AI model provider) and enter your own API key on the Settings page — the app will not switch to another model on its own if you have not configured it. | 该应用在您自己的电脑上运行，默认绑定到 loopback——运行该应用无需依赖我们的云。您在 Settings 页面设置 provider（AI 模型提供方）并输入您自己的 API key——除非您已设置，否则该应用不会自行切换到其他模型。 | COPY §3; index L99 |
| `what.card3.title` | ไม่พูดว่า “เสร็จ” ลอย ๆ เห็นต้นทุนและหลักฐานเองได้ | Does not just say “done” — you can see cost and evidence yourself | 不空口说“完成”——您可以亲自查看成本与证据 | COPY §3; index L103 |
| `what.card3.body` | ก่อนรันงาน แอปรายงานต้นทุนประมาณการจากตารางราคาที่ตั้งไว้ให้ — ถ้าไม่รู้ราคา แอปจะแสดง `unknown` อย่างตรงไปตรงมา แทนการเดาตัวเลข และทุกงานส่งออก evidence bundle (ชุดไฟล์หลักฐาน: manifest, artifact, SHA-256, usage) ที่ตรวจความถูกต้องซ้ำได้ด้วย `verify.sh` | Before running a task, the app reports an estimated cost from the configured price table — if the price is unknown, the app honestly shows `unknown` instead of guessing a number, and every task exports an evidence bundle (manifest, artifact, SHA-256, usage) that can be re-verified with `verify.sh`. | 运行任务前，该应用会根据已配置的价格表报告估算成本——如果不知道价格，该应用会如实显示 `unknown`，而不是猜一个数字；每项任务都会导出 evidence bundle（证据文件集：manifest、artifact、SHA-256、usage），可通过 `verify.sh` 再次验证其正确性。 | COPY §3; index L104 |
| `how.eyebrow` | วิธีทำงาน | How it works | 工作方式 | index L112 |
| `how.title` | ทำงานอย่างไร | How it works | 如何工作 | COPY §4; index L113 |
| `how.step1.title` | ขั้นที่ 1 — เปิดแอปและเปิดโมดูลงานแรก | Step 1 — Open the app and enable the first module | 第 1 步——打开应用并启用第一个模块 | COPY §4; index L117 |
| `how.step1.body` | เปิดแอปที่ `solocorp` แล้วไปที่หน้า Modules กดเปิดโมดูล **Content Creator** 1 คลิกก่อนเริ่มงานแรก ขั้นนี้ยังไม่ต้องใส่ key | Open the app with `solocorp`, go to the Modules page, and click once to enable the **Content Creator** module before starting your first task. No key is needed at this step. | 用 `solocorp` 打开应用，前往 Modules 页面，单击一次启用 **Content Creator** 模块，然后再开始您的第一项任务。此步骤尚不需要密钥。 | COPY §4; index L118 |
| `how.step2.title` | ขั้นที่ 2 — สั่งงานร่างแรก | Step 2 — Run the first draft task | 第 2 步——下达第一份草稿任务 | COPY §4; index L122 |
| `how.step2.body` | รันคำสั่งงานร่างแรก เช่น: | Run the first-draft command, for example: | 运行第一份草稿命令，例如： | COPY §4; index L123 |
| `how.step3.title` | ขั้นที่ 3 — รับไฟล์จริงและหลักฐาน แล้วให้คนรีวิว | Step 3 — Receive the real file and evidence, then have a person review it | 第 3 步——接收真实文件与证据，再交给人工审核 | COPY §4; index L132 |
| `how.step3.body` | คำสั่งจะคืนที่อยู่ไฟล์ (path) และค่า SHA-256 ของไฟล์ร่างแรก เปิดไฟล์นั้นอ่านได้ทันที ไฟล์นี้เป็นโครงร่างที่ต้องให้คนเติม/รีวิวก่อนใช้ บางส่วนอาจยังเป็น placeholder ถ้ายังไม่ได้เปิดโมดูล Content Creator คำสั่งจะหยุดที่ exit 1 พร้อมคำแนะนำให้ไปเปิดที่หน้า MCP hub — เป็นพฤติกรรมที่ตั้งใจ ไม่ใช่ข้อผิดพลาด | The command returns the file path and the SHA-256 value of the first draft file. Open that file and read it right away. This file is a scaffold that a person must complete/review before use; some parts may still be placeholders. If the Content Creator module is not yet enabled, the command stops with exit 1 and guidance to enable it on the MCP hub page — this is intended behaviour, not an error. | 该命令会返回文件路径和第一个草稿文件的 SHA-256 值。立即打开该文件阅读。此文件是框架稿，必须由人工补充/审核后才能使用，部分内容可能仍为 placeholder。如果尚未启用 Content Creator 模块，该命令会以 exit 1 停止，并提示您去 MCP hub 页面启用——这是预期的行为，不是错误。 | COPY §4; index L133 |
| `how.step4.title` | ขั้นที่ 4 — ใส่ key ของตัวเองเมื่อต้องการใช้ AI | Step 4 — Enter your own key when you want to use AI | 第 4 步——需要使用 AI 时输入您自己的密钥 | COPY §4; index L137 |
| `how.step4.body` | เมื่อต้องการให้โมเดล AI ทำงานต่อ ให้ไปที่หน้า Settings ใส่ provider / model และ API key ของคุณเอง ก่อนรันงานที่ต้องใช้โมเดล แอปจะแสดงต้นทุนประมาณการก่อน ถ้าไม่รู้จักราคา จะแสดง `unknown` แทนการเดาตัวเลข | When you want an AI model to continue working, go to the Settings page and enter your own provider / model and API key. Before running a task that uses a model, the app shows the estimated cost first; if the price is unknown, it shows `unknown` instead of guessing a number. | 当您需要 AI 模型继续工作时，前往 Settings 页面输入您自己的 provider / model 和 API key。在运行需要使用模型的任务之前，该应用会先显示估算成本；如果不知道价格，则显示 `unknown`，而不是猜一个数字。 | COPY §4; index L138 |
| `who.eyebrow` | เหมาะกับใคร | Who it is for | 适用人群 | index L147 |
| `who.title` | สำหรับใคร | Who it is for | 适用人群 | COPY §5; index L148 |
| `who.fit.title` | เหมาะกับตอนนี้ | Suitable now | 目前适合 | COPY §5; index L151 |
| `who.fit.item1` | คนทำงานคนเดียวหรือทีมเล็กที่ใช้ AI agents อยู่แล้ว และอยากลองติดตั้ง AXIS บนเครื่องตัวเองตามขั้นตอนงานแรกในหน้านี้ | Solo workers or small teams already using AI agents who want to try installing AXIS on their own machine following the first-task steps on this page. | 已经在使用的 AI agents 的个人工作者或小团队，并希望按照本页的第一个任务步骤，在自己的电脑上尝试安装 AXIS。 | COPY §5; index L153 |
| `who.fit.item2` | คนที่ต้องการใช้ provider และ API key ของตัวเอง และอยากเห็นต้นทุนประมาณการก่อนรันงานที่ต้องใช้โมเดล | People who want to use their own provider and API key, and want to see the estimated cost before running a task that uses a model. | 希望使用自己的 provider 和 API key，并希望在运行需要使用模型的任务之前看到估算成本的人。 | COPY §5; index L154 |
| `who.fit.item3` | ผู้ใช้ MCP client ภายนอกที่สนใจใช้โมดูลของแผนกเพียงตัวเดียว — AXIS ออกแบบให้ department MCP (โมดูลของแผนกที่เชื่อมต่อผ่าน MCP) ใช้แยกผ่าน MCP client ภายนอกได้โดยไม่ต้องพึ่ง CEO/Core MCP โมดูลที่ต้องพึ่งพาอื่นจะประกาศไว้ และฟีเจอร์นั้นจะถูกปิดอย่างชัดเจนเมื่อไม่มีพึ่งพา | Users of an external MCP client who want to use just one department module — AXIS is designed so that a department MCP (a department module connected via MCP) can be used separately through an external MCP client without depending on CEO/Core MCP. Modules that depend on others declare that dependency, and the feature is clearly disabled when the dependency is absent. | 希望只使用单个部门模块的外部 MCP client 用户——AXIS 的设计是：department MCP（通过 MCP 连接的部门模块）可通过外部 MCP client 单独使用，无需依赖 CEO/Core MCP。依赖其他模块的模块会予以声明，且在缺少依赖时该功能会被明确禁用。 | COPY §5; index L155 |
| `who.notFit.title` | ยังไม่เหมาะตอนนี้ | Not suitable yet | 目前不适合 | COPY §5; index L160 |
| `who.notFit.item1` | ผู้ที่ต้องการระบบบนคลาวด์/hosted สำหรับหลายผู้ใช้หรือทีมทันที — ปัจจุบันเป็น local-first สำหรับผู้ใช้คนเดียวบนเครื่องตัวเอง | People who want a cloud/hosted system for multiple users or a team right away — it is currently local-first, for a single user on their own machine. | 希望立即获得供多位用户或团队使用的云端/托管系统的人——目前它是本地优先的，仅供单个用户在自己的电脑上使用。 | COPY §5; index L162 |
| `who.notFit.item2` | ผู้ที่ต้องการชำระเงินหรือปลดล็อกแพ็กในตอนนี้ — ระบบชำระเงินยังไม่มีในขอบเขตปัจจุบัน | People who want to pay or unlock a package now — there is no payment system in the current scope. | 希望现在就付费或解锁套餐的人——当前范围内尚无支付系统。 | COPY §5; index L163 |
| `who.notFit.item3` | ผู้ที่คาดหวังสร้างภาพ/วิดีโอจริงจากในแอปตอนนี้ — ยังไม่เปิดในขั้นปัจจุบัน | People who expect to generate real images/videos inside the app now — this is not yet enabled in the current stage. | 希望现在就能在应用内生成真实图像/视频的人——当前阶段尚未启用此功能。 | COPY §5; index L164 |
| `status.eyebrow` | สถานะจริง | Actual status | 实际状态 | index L173 |
| `status.title` | สถานะปัจจุบัน | Current status | 当前状态 | COPY §6; index L174 |
| `status.lead` | อ่านสองกลุ่มนี้คู่กันก่อนติดตั้ง: สิ่งที่ทำแล้วตามเอกสารสถานะ กับสิ่งที่ยังไม่ผ่านหรือยังไม่มี | Read these two groups together before installing: what is done according to the status document, and what has not yet passed or does not yet exist. | 安装前请一并阅读这两组内容：根据状态文档已完成的内容，以及尚未通过或尚不存在的内容。 | COPY §6; index L175 |
| `status.implemented.title` | ทำแล้ว (Implemented) | Implemented (Implemented) | 已实现（Implemented） | COPY §6; index L179 |
| `status.implemented.item1` | AXIS มีแอป SoloCorp แบบ local-first ที่ implement แล้ว: หน้า home, chat, modules, tasks, settings และ live ในเครื่องของคุณเอง | AXIS has an implemented local-first SoloCorp app: the home, chat, modules, tasks, settings, and live pages on your own machine. | AXIS 已实现本地优先的 SoloCorp 应用：您自己电脑上的 home、chat、modules、tasks、settings 和 live 页面。 | COPY §6; index L181 |
| `status.implemented.item2` | เปิด/ปิดโมดูลแผนกและดูสถานะการเชื่อมต่อ/สุขภาพของแต่ละโมดูลได้จากหน้า Modules | Enable/disable department modules and view each module's connection status/health from the Modules page. | 可在 Modules 页面启用/停用部门模块，并查看每个模块的连接状态/健康状况。 | COPY §6; index L182 |
| `status.implemented.item3` | คุณตั้งค่า provider และใส่ API key ของคุณเองในหน้า Settings — แอปจะไม่สลับไปใช้โมเดลอื่นเองโดยที่คุณไม่ได้ตั้งค่าไว้ | You set up the provider and enter your own API key on the Settings page — the app will not switch to another model on its own if you have not configured it. | 您在 Settings 页面设置 provider 并输入您自己的 API key——除非您已设置，否则该应用不会自行切换到其他模型。 | COPY §6; index L183 |
| `status.implemented.item4` | เส้นทางการสั่งงานผ่าน CEO → สร้าง task → เรียกโมดูล → สถานะสุดท้าย ถูก implement ที่ระดับแอปและทดสอบแล้ว — การทดสอบระดับแอปใช้ fake MCP client (โปรแกรมจำลองฝั่งเชื่อมต่อโมดูลในการทดสอบ) | The task path CEO → create task → call module → final status is implemented at the app level and tested — the app-level test uses a fake MCP client (a simulated module-connection program used in testing). | CEO → 创建 task → 调用模块 → 最终状态 这条任务路径已在应用层面实现并完成测试——应用层测试使用 fake MCP client（测试中模拟模块连接的程序）。 | COPY §6; index L184 |
| `status.implemented.item5` | Content path ถูกทดสอบการทำงานจริงกับผู้ให้บริการรายเดียว (1 vendor) — ผู้ให้บริการที่ทดสอบคือ `maxplus.ai` / `deepseek-v4-flash` | The Content path was tested in real operation with a single provider (1 vendor) — the tested provider is `maxplus.ai` / `deepseek-v4-flash`. | Content 路径已与单个提供方（1 vendor）进行真实运行测试——测试的提供方为 `maxplus.ai` / `deepseek-v4-flash`。 | COPY §6; index L185 |
| `status.implemented.item6` | ก่อนรันงาน แอปรายงานต้นทุนประมาณการจากตารางราคาที่ตั้งไว้ให้ — ถ้าไม่รู้ราคา แอปจะแสดง `unknown` อย่างตรงไปตรงมา แทนการเดาตัวเลข | Before running a task, the app reports an estimated cost from the configured price table — if the price is unknown, the app honestly shows `unknown` instead of guessing a number. | 运行任务前，该应用会根据已配置的价格表报告估算成本——如果不知道价格，该应用会如实显示 `unknown`，而不是猜一个数字。 | COPY §6; index L186 |
| `status.implemented.item7` | ทุกงานส่งออก evidence bundle (manifest, artifact, SHA-256, usage) และตรวจความถูกต้องซ้ำได้ด้วย `verify.sh` | Every task exports an evidence bundle (manifest, artifact, SHA-256, usage) and can be re-verified with `verify.sh`. | 每项任务都会导出 evidence bundle（manifest、artifact、SHA-256、usage），并可通过 `verify.sh` 再次验证。 | COPY §6; index L187 |
| `status.pending.title` | ยังไม่ผ่าน / ยังไม่มี (Pending) | Not yet passed / not yet available (Pending) | 尚未通过 / 尚不存在（Pending） | COPY §6; index L192 |
| `status.pending.item1` | นี่คือซอฟต์แวร์ pre-release สำหรับผู้ใช้ช่วงทดลอง — เราระบุข้อจำกัดปัจจุบันอย่างเปิดเผยแทนคำรับประกัน | This is pre-release software for trial users — we state current limitations openly instead of giving guarantees. | 这是供试用用户使用的预发布软件——我们公开列明当前限制，而非作出保证。 | COPY §6; index L194 |
| `status.pending.item2` | การทดสอบกับผู้ใช้ภายนอก (E1) ยังไม่ผ่านเกณฑ์ — ยังไม่มีมนุษย์ภายนอกทดสอบ | External-user testing (E1) has not yet passed its criteria — no external human has tested it yet. | 外部用户测试 (E1) 尚未通过其标准——尚无外部人员进行测试。 | COPY §6; index L195 |
| `status.pending.item3` | การรับรองอิสระของตัวแอปยังไม่ผ่าน — การมี operational run ไม่ใช่การรับรองอิสระ (app-shell D3/D4 ยังไม่ผ่าน) | Independent certification of the app has not yet passed — having an operational run is not independent certification (app-shell D3/D4 not yet passed). | 该应用的独立认证尚未通过——有一次 operational run 并不等于独立认证（app-shell D3/D4 尚未通过）。 | COPY §6; index L196 |
| `status.pending.item4` | เส้นทางที่ทดสอบจริงใช้ผู้ให้บริการรายเดียว และเรียก endpoint แบบ `/chat/completions` — gateway ที่มีเฉพาะ `/responses` ยังไม่รองรับ จึงยังไม่รองรับ provider อื่นนอกเหนือเส้นทางที่ทดสอบจริง | The actually tested path uses a single provider and calls the `/chat/completions` endpoint — a gateway that only has `/responses` is not yet supported, so providers other than the actually tested path are not yet supported. | 真实测试路径使用单个提供方，并调用 `/chat/completions` 端点——仅有 `/responses` 的 gateway 尚不受支持，因此实际测试路径之外的其他 provider 尚不受支持。 | COPY §6; index L197 |
| `status.pending.item5` | ยังไม่มีบริการโฮสต์สำหรับหลายผู้ใช้, ระบบชำระเงินหรือตลาดโมดูล, การใช้ทุกแผนกพร้อมใช้ในแอป, หรือกลุ่มงานอัตโนมัติเต็มรูปแบบ | There is not yet a hosted service for multiple users, a payment system or module marketplace, use of all departments ready-to-use in the app, or a full-scale automation work pool. | 尚无面向多位用户的托管服务、支付系统或模块市场、应用内全部部门开箱即用的功能，也没有完整规模的自动化工作池。 | COPY §6; index L198 |
| `status.pending.item6` | ยังไม่เปิดการสร้างภาพ/วิดีโอจริงจากในแอปในขั้นปัจจุบัน | Generating real images/videos inside the app is not yet enabled in the current stage. | 在应用内生成真实图像/视频的功能在当前阶段尚未启用。 | COPY §6; index L199 |
| `getStarted.eyebrow` | เริ่มติดตั้ง | Start installation | 开始安装 | index L209 |
| `getStarted.title` | เริ่มต้นใช้งาน | Get started | 入门指南 | COPY §7; index L210 |
| `getStarted.intro` | ต้องมี Python 3.10+, `pipx` และอินเทอร์เน็ตตอนติดตั้ง — ไม่ต้องใช้ OpenCode, repo, Docker, GPU หรือบัญชีผู้ใช้ ติดตั้งใหม่เปิดใช้เฉพาะ `solocorp`, `central-bus`, `cto` ให้เปิดโมดูล Content Creator ที่หน้า Modules 1 คลิกก่อนเริ่มงานแรก และใส่ provider key ของคุณเองภายหลัง | Python 3.10+, `pipx`, and an internet connection are required for installation — OpenCode, a repo, Docker, a GPU, and a user account are not required. A fresh install enables only `solocorp`, `central-bus`, and `cto`; click once on the Modules page to enable the Content Creator module before your first task, and enter your own provider key afterwards. | 安装需要 Python 3.10+、`pipx` 和互联网连接——不需要 OpenCode、repo、Docker、GPU 或用户账户。全新安装仅启用 `solocorp`、`central-bus`、`cto`；请在 Modules 页面单击一次启用 Content Creator 模块，然后再开始第一项任务，之后再输入您自己的 provider key。 | COPY §7; index L213 |
| `getStarted.e1Line` | การทดสอบกับผู้ใช้ภายนอก (E1) ยังไม่ผ่านเกณฑ์ | External-user testing (E1) has not yet passed its criteria. | 外部用户测试 (E1) 尚未通过其标准。 | COPY §7; index L214 |
| `getStarted.codeLead` | หลังดาวน์โหลดและเทียบ `SHA256SUMS` แล้วจึงรันชุดคำสั่งนี้: | After downloading and checking against `SHA256SUMS`, run this set of commands: | 下载并对照 `SHA256SUMS` 校验后，再运行这组命令： | index L217 |
| `getStarted.step1.title` | ขั้นที่ 1 — เตรียมไฟล์แพ็กเกจและตรวจไฟล์ก่อนติดตั้ง | Step 1 — Prepare the package file and check it before installing | 第 1 步——准备软件包文件，并在安装前校验 | COPY §7; index L228 |
| `getStarted.step1.body` | ดาวน์โหลด `solocorp-0.1.0-py3-none-any.whl` จาก Releases (v0.1.0-rung1) พร้อม `SHA256SUMS` ตรวจด้วย `sha256sum` ว่าไฟล์ตรงกับที่ประกาศไว้ — ห้ามแตกไฟล์ `.whl` เอง | Download `solocorp-0.1.0-py3-none-any.whl` from Releases (v0.1.0-rung1) together with `SHA256SUMS`, and check with `sha256sum` that the file matches what is declared — do not unpack the `.whl` file yourself. | 从 Releases (v0.1.0-rung1) 下载 `solocorp-0.1.0-py3-none-any.whl` 和 `SHA256SUMS`，用 `sha256sum` 校验文件是否与公布的一致——不要自行解压 `.whl` 文件。 | COPY §7; index L229 |
| `getStarted.step2.title` | ขั้นที่ 2 — ติดตั้งและเปิดแอป | Step 2 — Install and open the app | 第 2 步——安装并打开应用 | COPY §7; index L232 |
| `getStarted.step2.body` | ติดตั้งด้วย `pipx install ./solocorp-0.1.0-py3-none-any.whl` แล้วรัน `solocorp` เพื่อเปิดแอปที่ `http://127.0.0.1:8766` (เฉพาะบนเครื่องของคุณ) | Install with `pipx install ./solocorp-0.1.0-py3-none-any.whl`, then run `solocorp` to open the app at `http://127.0.0.1:8766` (on your machine only). | 使用 `pipx install ./solocorp-0.1.0-py3-none-any.whl` 安装，然后运行 `solocorp`，在 `http://127.0.0.1:8766` 打开应用（仅在您的电脑上）。 | COPY §7; index L233 |
| `getStarted.step3.title` | ขั้นที่ 3 — เปิดโมดูล Content Creator ก่อนงานแรก | Step 3 — Enable the Content Creator module before the first task | 第 3 步——在第一项任务前启用 Content Creator 模块 | COPY §7; index L236 |
| `getStarted.step3.body` | ไปที่หน้า Modules (`/modules`) กดเปิดการ์ด Content Creator (`content-creator`) 1 คลิก รอสวิตช์เปลี่ยนเป็นเชื่อมต่อแล้วก่อนสั่งงาน | Go to the Modules page (`/modules`) and click once to enable the Content Creator card (`content-creator`). Wait for the switch to show as connected before issuing a task. | 前往 Modules 页面 (`/modules`)，单击一次启用 Content Creator 卡片 (`content-creator`)。在下达任务前，请等待开关变为已连接。 | COPY §7; index L237 |
| `getStarted.step4.title` | ขั้นที่ 4 — สั่งงานแรกให้ได้ไฟล์จริง | Step 4 — Run the first task to get a real file | 第 4 步——下达第一项任务以获得真实文件 | COPY §7; index L240 |
| `getStarted.step4.body` | หลังเปิด Content Creator แล้ว คำสั่ง `solocorp draft` สร้างไฟล์ร่างแรกได้โดยยังไม่ต้องใช้ key และคืน path ของไฟล์พร้อมค่า SHA-256 — ถ้ายังไม่เปิดโมดูล คำสั่งจะหยุดที่ exit 1 พร้อมคำแนะนำไปหน้า MCP hub (เป็นพฤติกรรมที่ตั้งใจ ไม่ใช่ข้อผิดพลาด) | After enabling Content Creator, the `solocorp draft` command creates the first draft file without needing a key yet, and returns the file path together with its SHA-256 value — if the module is not yet enabled, the command stops with exit 1 and guidance to go to the MCP hub page (this is intended behaviour, not an error). | 启用 Content Creator 后，`solocorp draft` 命令无需密钥即可创建第一个草稿文件，并返回文件路径及其 SHA-256 值——如果尚未启用该模块，该命令会以 exit 1 停止，并提示前往 MCP hub 页面（这是预期的行为，不是错误）。 | COPY §7; index L241 |
| `getStarted.step5.title` | ขั้นที่ 5 — ใส่ provider key ของตัวเองเมื่อต้องการใช้ AI | Step 5 — Enter your own provider key when you want to use AI | 第 5 步——需要使用 AI 时输入您自己的 provider key | COPY §7; index L244 |
| `getStarted.step5.body` | ไปที่หน้า Settings ใส่ provider ของคุณเองภายหลังเมื่อต้องการใช้ AI turn provider key ของคุณเก็บในเครื่องของคุณเองที่ `provider.credentials.json` (สิทธิ์ไฟล์ 0600) ไม่ผ่านเซิร์ฟเวอร์ของเรา | Go to the Settings page and enter your own provider later when you want to use AI. Your provider key is stored on your own machine at `provider.credentials.json` (file permissions 0600); it does not pass through our server. | 前往 Settings 页面，在需要使用 AI 时再输入您自己的 provider。您的 provider key 存储在您自己电脑上的 `provider.credentials.json`（文件权限 0600），不会经过我们的服务器。 | COPY §7; index L245 |
| `faq.title` | คำถามที่พบบ่อย | Frequently asked questions | 常见问题 | COPY §8; index L255 |
| `faq.q1` | ต้องมี account หรือเซิร์ฟเวอร์ของ AXIS ไหม | Do I need an account or an AXIS server? | 我需要账户或 AXIS 服务器吗？ | COPY §8; index L259 |
| `faq.a1` | ไม่ต้อง โปรแกรมรันบนเครื่องของคุณเอง เปิดเฉพาะ `127.0.0.1` เป็นค่าเริ่มต้น และข้อมูลอยู่บนเครื่องของคุณ | No. The program runs on your own machine, binds only to `127.0.0.1` by default, and your data stays on your machine. | 不需要。该程序在您自己的电脑上运行，默认仅绑定 `127.0.0.1`，您的数据保存在您的电脑上。 | COPY §8; index L260 |
| `faq.q2` | ไฟล์ร่างแรกพร้อมนำไปเผยแพร่เลยไหม | Is the first draft file ready to publish right away? | 第一个草稿文件可以直接发布吗？ | COPY §8; index L263 |
| `faq.a2` | ยังไม่พร้อม ไฟล์แรกเป็นโครงร่างที่ต้องให้คนเติม/รีวิวก่อนใช้ และผลลัพธ์ระบุ `human_review_required: true` บางส่วนในไฟล์อาจยังเป็น placeholder | Not yet. The first file is a scaffold that a person must complete/review before use, and the result states `human_review_required: true`. Some parts of the file may still be placeholders. | 还不能。第一个文件是框架稿，必须由人工补充/审核后才能使用，结果中标注了 `human_review_required: true`，文件中的部分内容可能仍为 placeholder。 | COPY §8; index L264 |
| `faq.q3` | AI ใช้ key ของใคร และ key ถูกเก็บที่ไหน | Whose key does the AI use, and where is the key stored? | AI 使用谁的密钥，密钥存储在哪里？ | COPY §8; index L267 |
| `faq.a3` | ใช้ key ของคุณเอง ใส่ที่หน้า Settings เมื่อต้องการใช้ AI turn provider key ของคุณเก็บในเครื่องของคุณเองที่ `provider.credentials.json` (สิทธิ์ไฟล์ 0600) ไม่ผ่านเซิร์ฟเวอร์ของเรา | Your own key. Enter it on the Settings page when you want to use AI. Your provider key is stored on your own machine at `provider.credentials.json` (file permissions 0600); it does not pass through our server. | 使用您自己的密钥。在需要使用 AI 时，在 Settings 页面输入。您的 provider key 存储在您自己电脑上的 `provider.credentials.json`（文件权限 0600），不会经过我们的服务器。 | COPY §8; index L268 |
| `faq.q4` | AXIS เสร็จสมบูรณ์หรือได้รับการรับรองแล้วหรือยัง | Is AXIS complete or certified yet? | AXIS 完成了吗？获得认证了吗？ | COPY §8; index L271 |
| `faq.a4` | ยัง รายการนี้ยังเป็น pre-release และต้องอ่านคู่กับส่วนสถานะปัจจุบัน: การทดสอบกับผู้ใช้ภายนอก (E1) ยังไม่ผ่านเกณฑ์ และการรับรองอิสระของตัวแอปยังไม่ผ่าน อ่านเอกสารสถานะฉบับเต็มใน repo (`docs/STATUS.md`) เพื่อดูข้อจำกัดทั้งหมด | Not yet. This is still pre-release and must be read together with the Current status section: external-user testing (E1) has not yet passed its criteria, and independent certification of the app has not yet passed. Read the full status document in the repo (`docs/STATUS.md`) for all limitations. | 还没有。本版本仍为预发布，必须结合“当前状态”一节阅读：外部用户测试 (E1) 尚未通过其标准，该应用的独立认证尚未通过。请阅读 repo 中的完整状态文档 (`docs/STATUS.md`) 以了解全部限制。 | COPY §8; index L272 |
| `faq.q5` | ใช้โมดูลของแผนกเพียงตัวเดียวโดยไม่ลงทั้งระบบได้ไหม | Can I use just one department module without installing the whole system? | 可以只使用单个部门模块而不安装整个系统吗？ | COPY §8; index L275 |
| `faq.a5` | AXIS ออกแบบให้ department MCP ใช้แยกผ่าน MCP client ภายนอกได้โดยไม่ต้องพึ่ง CEO/Core MCP — โมดูลที่ต้องพึ่งพาอื่นจะประกาศไว้ และฟีเจอร์นั้นจะถูกปิดอย่างชัดเจนเมื่อไม่มีพึ่งพา | AXIS is designed so that a department MCP can be used separately through an external MCP client without depending on CEO/Core MCP — modules that depend on others declare that dependency, and the feature is clearly disabled when the dependency is absent. | AXIS 的设计是：department MCP 可通过外部 MCP client 单独使用，无需依赖 CEO/Core MCP——依赖其他模块的模块会予以声明，且在缺少依赖时该功能会被明确禁用。 | COPY §8; index L276 |
| `ctaFinal.title` | เริ่มต้นใช้งาน | Get started | 开始入门 | index L286 |
| `ctaFinal.text` | เปิดแอปที่ `solocorp` แล้วไปที่หน้า Modules กดเปิดโมดูล Content Creator 1 คลิกก่อนเริ่มงานแรก ขั้นนี้ยังไม่ต้องใส่ key | Open the app with `solocorp`, go to the Modules page, and click once to enable the Content Creator module before your first task. No key is needed at this step. | 用 `solocorp` 打开应用，前往 Modules 页面，单击一次启用 Content Creator 模块，然后再开始您的第一项任务。此步骤尚不需要密钥。 | index L287 |
| `ctaFinal.button` | เริ่มต้นใช้งาน | Get started | 开始使用 | index L288 |
| `footer.brand` | AXIS | AXIS | AXIS | COPY §9; index L298 |
| `footer.badgePreRelease` | Pre-release | Pre-release | 预发布 | COPY §9; index L298 (คงรูป) |
| `footer.captionDraft` | Draft — ยังไม่เผยแพร่ | Draft — not yet published | 草稿——尚未发布 | index L299 |
| `footer.ariaNav` | นำทางท้ายหน้า | Footer navigation | 页脚导航 | index L302 |
| `footer.navHeading` | นำทางในหน้า | On this page | 本页导航 | COPY §9; index L303 |
| `footer.docsHeading` | เอกสารต้นทางใน repo | Source documents in the repo | repo 中的源文档 | COPY §9; index L315 |
| `footer.doc1` | สถานะปัจจุบันของระบบ (`docs/STATUS.md`) | Current system status (`docs/STATUS.md`) | 系统当前状态 (`docs/STATUS.md`) | COPY §9; index L317 |
| `footer.doc2` | ชุดส่งมอบสำหรับผู้ใช้ใหม่ (`docs/rung1/OUTSIDER-KIT.md`) | Delivery kit for new users (`docs/rung1/OUTSIDER-KIT.md`) | 面向新用户的交付套件 (`docs/rung1/OUTSIDER-KIT.md`) | COPY §9; index L318 |
| `footer.doc3` | คู่มือเริ่มต้นใช้งาน (`QUICKSTART.md`) | Getting-started guide (`QUICKSTART.md`) | 入门指南 (`QUICKSTART.md`) | COPY §9; index L319 |
| `footer.doc4` | ทิศทางผลิตภัณฑ์ (`docs/prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md`) | Product direction (`docs/prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md`) | 产品方向 (`docs/prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md`) | COPY §9; index L320 |
| `footer.contact` | นี่เป็นการเผยแพร่รอบแรก — ช่องทางติดต่อและข้อเสนอแนะจะประกาศพร้อมหน้าเว็บ (Owner ยืนยันภายหลัง) | This is the first release round — contact and feedback channels will be announced together with the website (Owner to confirm later). | 这是第一轮发布——联系方式和反馈渠道将随网站一同公布（Owner 待确认）。 | COPY §9; index L325 |
| `controls.theme.label` | ธีม | Theme | 主题 | PROVISIONAL — ยังไม่มี UX สเปกล็อก; UI-SPEC-V2 L32 ระบุไม่มีปุ่มสลับธีมในรอบนี้; ค่านี้ให้สเปกรอบถัดไปล็อกซ้ำ |
| `controls.theme.light` | สว่าง | Light | 浅色 | PROVISIONAL — ข้อเสนอชั่วคราว รอ UI สเปกล็อกซ้ำ |
| `controls.theme.dark` | มืด | Dark | 深色 | PROVISIONAL — ข้อเสนอชั่วคราว รอ UI สเปกล็อกซ้ำ |
| `controls.theme.auto` | ตามระบบ | System | 跟随系统 | PROVISIONAL — ข้อเสนอชั่วคราว รอ UI สเปกล็อกซ้ำ |
| `controls.theme.aria` | สลับธีม | Switch theme | 切换主题 | PROVISIONAL — ข้อเสนอชั่วคราว รอ UI สเปกล็อกซ้ำ |
| `controls.themeToggleToDark` | สลับไปโหมดมืด | Switch to dark mode | 切换到深色模式 | ป้ายปุ่มธีมไอคอนเดี่ยวใน Hero ตามคำสั่ง Owner รอบ v4 |
| `controls.themeToggleToLight` | สลับไปโหมดสว่าง | Switch to light mode | 切换到浅色模式 | ป้ายปุ่มธีมไอคอนเดี่ยวใน Hero ตามคำสั่ง Owner รอบ v4 |
| `controls.language.label` | ภาษา | Language | 语言 | PROVISIONAL — ข้อเสนอชั่วคราว รอ UI สเปกล็อกซ้ำ |
| `controls.language.th` | ไทย | ไทย (Thai) | 泰语 | PROVISIONAL — ชื่อภาษาในเมนูสลับภาษา: แสดง endonym ของแต่ละภาษา; ค่า th/en/zh โปรดคง endonym ไว้เมื่อ frontend ฝัง |
| `controls.language.en` | English | English | 英文（English） | PROVISIONAL — endonym คงรูป |
| `controls.language.zh` | 中文 | Chinese (Simplified) | 中文（简体） | PROVISIONAL — endonym คงรูป; เนื้อหาใช้简体 |
| `controls.language.aria` | เลือกภาษา | Select language | 选择语言 | PROVISIONAL — ข้อเสนอชั่วคราว รอ UI สเปกล็อกซ้ำ |

## คีย์เสี่ยงปุ่มล้น (EN/ZH ยาวกว่า TH ในแถบนำทาง/ปุ่ม) + ฉบับสั้นสำรอง

frontend: ถ้าพื้นที่ nav/CTA ไม่พอ ให้ใช้ฉบับสั้นสำรองด้านล่างแทนค่าในตาราง (ความหมายสถานะไม่เปลี่ยน) — คีย์อื่นที่มีความยาวในเนื้อความ (hero/code/status/faq/get-started) เป็นข้อความอ่าน ไม่ใช่ปุ่ม จึงไม่เสี่ยงล้นแถบนำทาง

| key | ปัญหา | ฉบับสั้นสำรอง EN | ฉบับสั้นสำรอง ZH |
|:--|:--|:--|:--|
| `nav.who` | EN `Who it is for` (13 ตัวอักษรเมื่อเทียบ `who` อื่น) อาจดันแถบ nav | `Who` | `适用人群` (คงเดิม — สั้นพอแล้ว) |
| `nav.status` | EN `Current status` ยาวกว่าเพื่อนร่วมแถว | `Status` | `状态` |
| `nav.faq` | EN `FAQ` สั้นพอแล้ว; ZH `常见问题` 4 ตัวอักษรพอดี | (คงเดิม) | (คงเดิม) |
| `hero.cta.primary` / `nav.getStarted` / `ctaFinal.button` | ปุ่มหลัก — EN `Get started` และ ZH `开始使用`/`开始入门` ใช้ได้ แต่ ZH สองคีย์ไม่ตรงกันโดยเจตนาตามต้นฉบับไทยที่ต่างบริบท (ปุ่ม vs หัวข้อ) หากพื้นที่ปุ่มคับ ให้ใช้ `开始使用` ทั้งสองคีย์ | `Get started` (คงเดิม) | `开始使用` |
| `hero.cta.statusLink` | ลิงก์ข้อความ EN `Read the actual status and limitations` ยาว — ในมือถืออาจwrapหลายบรรทัด (ไม่ใช่ปุ่ม ยอมรับได้) | `Status & limitations` | `查看状态与限制` |
| `stage.step2.title` | EN `Real file + SHA-256` รองรับได้ในแผง 3 คอลัมน์; ZH `真实文件 + SHA-256` พอดี | (คงเดิม) | (คงเดิม) |
| `controls.language.*` | ป้ายเมนูสลับภาษาเป็นค่าชั่วคราว — ถ้า UI ใช้ปุ่มแยก `TH/EN/中文` ให้ถือว่า endonym ในตารางคือ aria/name เต็ม ไม่ใช่ป้ายปุ่มสั้น | `TH / EN / 中文` (ปุ่ม) | `TH / EN / 中文` (ปุ่ม) |

## จุดกำกวมที่ขอ CEO ตัดสิน (ไม่เดาเอง)

1. **`hero.title` (H1) — ไม่แปล:** ต้นฉบับเว็บปัจจุบันเป็นอังกฤษล้วน (`One Axis, Multiple Identities.`) และ COPY ระบุคัดตรงตัวจาก README ผมคงรูปทุกภาษา หาก CEO ต้องการ H1 เป็นภาษาไทย/จีนจริง ต้องสั่งแก้สเปก/copy ก่อน frontend ฝังค่าแปลจริง
2. **`controls.theme.*` / `controls.language.*` — ไม่มีสเปกล็อก:** UI-SPEC-V2 L32 ปฏิเสธปุ่มสลับธีมในรอบนั้น และยังไม่มี UX สเปกป้ายคอนโทรลภาษา ผมเสนอป้ายสั้นชั่วคราวตามตารางและทำเครื่องหมาย PROVISIONAL ทุกบรรทัด — CEO/UX รอบถัดไปล็อกซ้ำหรือเปลี่ยนได้โดยไม่กระทบความหมายหน้าเว็บ
3. **ตัวอย่างคำสั่ง `solocorp draft --title "ทดสอบระบบครั้งแรก" …` (HOW ขั้นที่ 2 ใน index/COPY):** ค่าข้างใน `--title/--topic/--audience` เป็นตัวอย่างข้อมูลผู้ใช้ ไม่ใช่ข้อความ UI ผมคงรูปไทยเดิมตามกติกา “คำสั่งห้ามแปล” — หากประสงค์ให้ตัวอย่างคำสั่งเปลี่ยนตามภาษาที่เลือก (เช่น EN version ใช้ค่าอังกฤษ) ต้องตัดสินแยก เพราะเปลี่ยนพฤติกรรมคำสั่งตัวอย่างที่ผู้ใช้คัดลอกไปรัน
4. **`status.pending.item4` / `implemented.item5` — ขอบเขต 1 vendor:** guardrail R-03 เป็น BLOCKED-CONFLICT (STATUS vs README/PRD) แต่ข้อความบนหน้าใช้ถ้อยคำที่ CEO อนุญาตแล้วตาม COPY §6 ผมแปลตามข้อความบนหน้าตรง ๆ ครบเงื่อนไขทุกภาษา โดยไม่ขยายเป็น “ยืนยัน E2E สำเร็จ” — โปรดให้ Legal ตรวจซ้ำในรอบสร้างจริงตามที่ระบุใน WHAT

## ภาคผนวก: JSON dictionary พร้อมฝัง (th/en/zh)

ค่าตรงตารางด้านบนทุกคีย์ — frontend ฝังเป็นอ็อบเจกต์นี้ได้เลยโดยไม่ต้องแปลเอง

```json
{
  "th": {
    "meta.title": "AXIS — Draft (ยังไม่เผยแพร่)",
    "meta.description": "AXIS — Draft ยังไม่เผยแพร่ · Pre-release · Local-first · รันบนเครื่องของคุณ (127.0.0.1)",
    "a11y.skipLink": "ข้ามไปที่เนื้อหา",
    "draft.banner": "Draft — ยังไม่เผยแพร่ · หน้านี้ดูบนเครื่องของคุณเท่านั้น (127.0.0.1) และยังไม่ใช่หน้าเว็บที่เผยแพร่จริง",
    "brand.ariaBackToTop": "AXIS — กลับไปด้านบนของหน้า",
    "nav.ariaMain": "เมนูหลัก",
    "nav.menuButtonSr": "เมนูนำทาง",
    "copy.ariaCopy": "คัดลอกคำสั่ง",
    "live.copied": "คัดลอกแล้ว",
    "live.copyFallback": "คัดลอกอัตโนมัติไม่ได้ เลือกข้อความในบล็อกไว้ให้แล้ว",
    "nav.brand": "AXIS",
    "nav.badgePreRelease": "Pre-release",
    "nav.what": "AXIS คืออะไร",
    "nav.how": "ทำงานอย่างไร",
    "nav.who": "สำหรับใคร",
    "nav.status": "สถานะปัจจุบัน",
    "nav.faq": "คำถามที่พบบ่อย",
    "nav.getStarted": "เริ่มต้นใช้งาน",
    "hero.pill": "Pre-release · Local-first · รันบนเครื่องคุณ (127.0.0.1)",
    "hero.title": "One Axis, Multiple Identities.",
    "hero.lead": "โปรแกรมบนเครื่องของคุณที่จำลอง “องค์กร” ของเอเจนต์ AI — บรีฟงานครั้งเดียว งานมีเจ้าของเป็นแผนก และส่งกลับมาเป็นไฟล์จริงที่ตรวจซ้ำได้",
    "hero.cta.primary": "เริ่มต้นใช้งาน",
    "hero.cta.statusLink": "อ่านสถานะจริงและข้อจำกัด",
    "hero.codeCaption": "ดาวน์โหลด `solocorp-0.1.0-py3-none-any.whl` จาก Releases (v0.1.0-rung1) พร้อม `SHA256SUMS` ไว้ในโฟลเดอร์ปัจจุบัน และตรวจด้วย `sha256sum` เทียบ `SHA256SUMS` ก่อนติดตั้ง — ต้องมี Python 3.10+, `pipx` และอินเทอร์เน็ตตอนติดตั้ง (ดูขั้นตอนในส่วนเริ่มต้นใช้งาน)",
    "stage.step1.title": "บรีฟงาน",
    "stage.step1.text": "บรีฟงานครั้งเดียว",
    "stage.step2.title": "ไฟล์จริง + SHA-256",
    "stage.step2.text": "คำสั่งจะคืนที่อยู่ไฟล์ (path) และค่า SHA-256 ของไฟล์ร่างแรก",
    "stage.step3.title": "ให้คนรีวิว",
    "stage.step3.text": "ไฟล์นี้เป็นโครงร่างที่ต้องให้คนเติม/รีวิวก่อนใช้ และระบุ `human_review_required: true`",
    "stage.figcaption": "ตัวอย่างขั้นตอนการทำงานของ AXIS — ภาพประกอบ ไม่ใช่หน้าจอแอปจริงหรือผลการรันจริง",
    "what.eyebrow": "ภาพรวม",
    "what.title": "AXIS คืออะไร",
    "what.card1.title": "งานทุกชิ้นมีเจ้าของชัดเจน",
    "what.card1.body": "AXIS ออกแบบให้ทุกงานมีหัวหน้าแผนกเป็นเจ้าของผลลัพธ์ และผู้เชี่ยวชาญเป็นผู้ลงมือ การส่งต่องานมีโครงสร้างและบันทึกไว้ คำสั่งและสถานะวิ่งระหว่างหัวหน้าแผนก ส่วนไฟล์และข้อมูลวิ่งผ่าน Central Bus (ช่องทางกลางของระบบ)",
    "what.card2.title": "รันบนเครื่องคุณ ใช้ key ของคุณ",
    "what.card2.body": "แอปทำงานบนเครื่องของคุณเองและผูกกับ loopback เป็นค่าเริ่มต้น — ไม่ต้องพึ่งคลาวด์ของเราในการรันแอป คุณตั้งค่า provider (ผู้ให้บริการโมเดล AI) และใส่ API key ของคุณเองในหน้า Settings — แอปจะไม่สลับไปใช้โมเดลอื่นเองโดยที่คุณไม่ได้ตั้งค่าไว้",
    "what.card3.title": "ไม่พูดว่า “เสร็จ” ลอย ๆ เห็นต้นทุนและหลักฐานเองได้",
    "what.card3.body": "ก่อนรันงาน แอปรายงานต้นทุนประมาณการจากตารางราคาที่ตั้งไว้ให้ — ถ้าไม่รู้ราคา แอปจะแสดง `unknown` อย่างตรงไปตรงมา แทนการเดาตัวเลข และทุกงานส่งออก evidence bundle (ชุดไฟล์หลักฐาน: manifest, artifact, SHA-256, usage) ที่ตรวจความถูกต้องซ้ำได้ด้วย `verify.sh`",
    "how.eyebrow": "วิธีทำงาน",
    "how.title": "ทำงานอย่างไร",
    "how.step1.title": "ขั้นที่ 1 — เปิดแอปและเปิดโมดูลงานแรก",
    "how.step1.body": "เปิดแอปที่ `solocorp` แล้วไปที่หน้า Modules กดเปิดโมดูล **Content Creator** 1 คลิกก่อนเริ่มงานแรก ขั้นนี้ยังไม่ต้องใส่ key",
    "how.step2.title": "ขั้นที่ 2 — สั่งงานร่างแรก",
    "how.step2.body": "รันคำสั่งงานร่างแรก เช่น:",
    "how.step3.title": "ขั้นที่ 3 — รับไฟล์จริงและหลักฐาน แล้วให้คนรีวิว",
    "how.step3.body": "คำสั่งจะคืนที่อยู่ไฟล์ (path) และค่า SHA-256 ของไฟล์ร่างแรก เปิดไฟล์นั้นอ่านได้ทันที ไฟล์นี้เป็นโครงร่างที่ต้องให้คนเติม/รีวิวก่อนใช้ บางส่วนอาจยังเป็น placeholder ถ้ายังไม่ได้เปิดโมดูล Content Creator คำสั่งจะหยุดที่ exit 1 พร้อมคำแนะนำให้ไปเปิดที่หน้า MCP hub — เป็นพฤติกรรมที่ตั้งใจ ไม่ใช่ข้อผิดพลาด",
    "how.step4.title": "ขั้นที่ 4 — ใส่ key ของตัวเองเมื่อต้องการใช้ AI",
    "how.step4.body": "เมื่อต้องการให้โมเดล AI ทำงานต่อ ให้ไปที่หน้า Settings ใส่ provider / model และ API key ของคุณเอง ก่อนรันงานที่ต้องใช้โมเดล แอปจะแสดงต้นทุนประมาณการก่อน ถ้าไม่รู้จักราคา จะแสดง `unknown` แทนการเดาตัวเลข",
    "who.eyebrow": "เหมาะกับใคร",
    "who.title": "สำหรับใคร",
    "who.fit.title": "เหมาะกับตอนนี้",
    "who.fit.item1": "คนทำงานคนเดียวหรือทีมเล็กที่ใช้ AI agents อยู่แล้ว และอยากลองติดตั้ง AXIS บนเครื่องตัวเองตามขั้นตอนงานแรกในหน้านี้",
    "who.fit.item2": "คนที่ต้องการใช้ provider และ API key ของตัวเอง และอยากเห็นต้นทุนประมาณการก่อนรันงานที่ต้องใช้โมเดล",
    "who.fit.item3": "ผู้ใช้ MCP client ภายนอกที่สนใจใช้โมดูลของแผนกเพียงตัวเดียว — AXIS ออกแบบให้ department MCP (โมดูลของแผนกที่เชื่อมต่อผ่าน MCP) ใช้แยกผ่าน MCP client ภายนอกได้โดยไม่ต้องพึ่ง CEO/Core MCP โมดูลที่ต้องพึ่งพาอื่นจะประกาศไว้ และฟีเจอร์นั้นจะถูกปิดอย่างชัดเจนเมื่อไม่มีพึ่งพา",
    "who.notFit.title": "ยังไม่เหมาะตอนนี้",
    "who.notFit.item1": "ผู้ที่ต้องการระบบบนคลาวด์/hosted สำหรับหลายผู้ใช้หรือทีมทันที — ปัจจุบันเป็น local-first สำหรับผู้ใช้คนเดียวบนเครื่องตัวเอง",
    "who.notFit.item2": "ผู้ที่ต้องการชำระเงินหรือปลดล็อกแพ็กในตอนนี้ — ระบบชำระเงินยังไม่มีในขอบเขตปัจจุบัน",
    "who.notFit.item3": "ผู้ที่คาดหวังสร้างภาพ/วิดีโอจริงจากในแอปตอนนี้ — ยังไม่เปิดในขั้นปัจจุบัน",
    "status.eyebrow": "สถานะจริง",
    "status.title": "สถานะปัจจุบัน",
    "status.lead": "อ่านสองกลุ่มนี้คู่กันก่อนติดตั้ง: สิ่งที่ทำแล้วตามเอกสารสถานะ กับสิ่งที่ยังไม่ผ่านหรือยังไม่มี",
    "status.implemented.title": "ทำแล้ว (Implemented)",
    "status.implemented.item1": "AXIS มีแอป SoloCorp แบบ local-first ที่ implement แล้ว: หน้า home, chat, modules, tasks, settings และ live ในเครื่องของคุณเอง",
    "status.implemented.item2": "เปิด/ปิดโมดูลแผนกและดูสถานะการเชื่อมต่อ/สุขภาพของแต่ละโมดูลได้จากหน้า Modules",
    "status.implemented.item3": "คุณตั้งค่า provider และใส่ API key ของคุณเองในหน้า Settings — แอปจะไม่สลับไปใช้โมเดลอื่นเองโดยที่คุณไม่ได้ตั้งค่าไว้",
    "status.implemented.item4": "เส้นทางการสั่งงานผ่าน CEO → สร้าง task → เรียกโมดูล → สถานะสุดท้าย ถูก implement ที่ระดับแอปและทดสอบแล้ว — การทดสอบระดับแอปใช้ fake MCP client (โปรแกรมจำลองฝั่งเชื่อมต่อโมดูลในการทดสอบ)",
    "status.implemented.item5": "Content path ถูกทดสอบการทำงานจริงกับผู้ให้บริการรายเดียว (1 vendor) — ผู้ให้บริการที่ทดสอบคือ `maxplus.ai` / `deepseek-v4-flash`",
    "status.implemented.item6": "ก่อนรันงาน แอปรายงานต้นทุนประมาณการจากตารางราคาที่ตั้งไว้ให้ — ถ้าไม่รู้ราคา แอปจะแสดง `unknown` อย่างตรงไปตรงมา แทนการเดาตัวเลข",
    "status.implemented.item7": "ทุกงานส่งออก evidence bundle (manifest, artifact, SHA-256, usage) และตรวจความถูกต้องซ้ำได้ด้วย `verify.sh`",
    "status.pending.title": "ยังไม่ผ่าน / ยังไม่มี (Pending)",
    "status.pending.item1": "นี่คือซอฟต์แวร์ pre-release สำหรับผู้ใช้ช่วงทดลอง — เราระบุข้อจำกัดปัจจุบันอย่างเปิดเผยแทนคำรับประกัน",
    "status.pending.item2": "การทดสอบกับผู้ใช้ภายนอก (E1) ยังไม่ผ่านเกณฑ์ — ยังไม่มีมนุษย์ภายนอกทดสอบ",
    "status.pending.item3": "การรับรองอิสระของตัวแอปยังไม่ผ่าน — การมี operational run ไม่ใช่การรับรองอิสระ (app-shell D3/D4 ยังไม่ผ่าน)",
    "status.pending.item4": "เส้นทางที่ทดสอบจริงใช้ผู้ให้บริการรายเดียว และเรียก endpoint แบบ `/chat/completions` — gateway ที่มีเฉพาะ `/responses` ยังไม่รองรับ จึงยังไม่รองรับ provider อื่นนอกเหนือเส้นทางที่ทดสอบจริง",
    "status.pending.item5": "ยังไม่มีบริการโฮสต์สำหรับหลายผู้ใช้, ระบบชำระเงินหรือตลาดโมดูล, การใช้ทุกแผนกพร้อมใช้ในแอป, หรือกลุ่มงานอัตโนมัติเต็มรูปแบบ",
    "status.pending.item6": "ยังไม่เปิดการสร้างภาพ/วิดีโอจริงจากในแอปในขั้นปัจจุบัน",
    "getStarted.eyebrow": "เริ่มติดตั้ง",
    "getStarted.title": "เริ่มต้นใช้งาน",
    "getStarted.intro": "ต้องมี Python 3.10+, `pipx` และอินเทอร์เน็ตตอนติดตั้ง — ไม่ต้องใช้ OpenCode, repo, Docker, GPU หรือบัญชีผู้ใช้ ติดตั้งใหม่เปิดใช้เฉพาะ `solocorp`, `central-bus`, `cto` ให้เปิดโมดูล Content Creator ที่หน้า Modules 1 คลิกก่อนเริ่มงานแรก และใส่ provider key ของคุณเองภายหลัง",
    "getStarted.e1Line": "การทดสอบกับผู้ใช้ภายนอก (E1) ยังไม่ผ่านเกณฑ์",
    "getStarted.codeLead": "หลังดาวน์โหลดและเทียบ `SHA256SUMS` แล้วจึงรันชุดคำสั่งนี้:",
    "getStarted.step1.title": "ขั้นที่ 1 — เตรียมไฟล์แพ็กเกจและตรวจไฟล์ก่อนติดตั้ง",
    "getStarted.step1.body": "ดาวน์โหลด `solocorp-0.1.0-py3-none-any.whl` จาก Releases (v0.1.0-rung1) พร้อม `SHA256SUMS` ตรวจด้วย `sha256sum` ว่าไฟล์ตรงกับที่ประกาศไว้ — ห้ามแตกไฟล์ `.whl` เอง",
    "getStarted.step2.title": "ขั้นที่ 2 — ติดตั้งและเปิดแอป",
    "getStarted.step2.body": "ติดตั้งด้วย `pipx install ./solocorp-0.1.0-py3-none-any.whl` แล้วรัน `solocorp` เพื่อเปิดแอปที่ `http://127.0.0.1:8766` (เฉพาะบนเครื่องของคุณ)",
    "getStarted.step3.title": "ขั้นที่ 3 — เปิดโมดูล Content Creator ก่อนงานแรก",
    "getStarted.step3.body": "ไปที่หน้า Modules (`/modules`) กดเปิดการ์ด Content Creator (`content-creator`) 1 คลิก รอสวิตช์เปลี่ยนเป็นเชื่อมต่อแล้วก่อนสั่งงาน",
    "getStarted.step4.title": "ขั้นที่ 4 — สั่งงานแรกให้ได้ไฟล์จริง",
    "getStarted.step4.body": "หลังเปิด Content Creator แล้ว คำสั่ง `solocorp draft` สร้างไฟล์ร่างแรกได้โดยยังไม่ต้องใช้ key และคืน path ของไฟล์พร้อมค่า SHA-256 — ถ้ายังไม่เปิดโมดูล คำสั่งจะหยุดที่ exit 1 พร้อมคำแนะนำไปหน้า MCP hub (เป็นพฤติกรรมที่ตั้งใจ ไม่ใช่ข้อผิดพลาด)",
    "getStarted.step5.title": "ขั้นที่ 5 — ใส่ provider key ของตัวเองเมื่อต้องการใช้ AI",
    "getStarted.step5.body": "ไปที่หน้า Settings ใส่ provider ของคุณเองภายหลังเมื่อต้องการใช้ AI turn provider key ของคุณเก็บในเครื่องของคุณเองที่ `provider.credentials.json` (สิทธิ์ไฟล์ 0600) ไม่ผ่านเซิร์ฟเวอร์ของเรา",
    "faq.title": "คำถามที่พบบ่อย",
    "faq.q1": "ต้องมี account หรือเซิร์ฟเวอร์ของ AXIS ไหม",
    "faq.a1": "ไม่ต้อง โปรแกรมรันบนเครื่องของคุณเอง เปิดเฉพาะ `127.0.0.1` เป็นค่าเริ่มต้น และข้อมูลอยู่บนเครื่องของคุณ",
    "faq.q2": "ไฟล์ร่างแรกพร้อมนำไปเผยแพร่เลยไหม",
    "faq.a2": "ยังไม่พร้อม ไฟล์แรกเป็นโครงร่างที่ต้องให้คนเติม/รีวิวก่อนใช้ และผลลัพธ์ระบุ `human_review_required: true` บางส่วนในไฟล์อาจยังเป็น placeholder",
    "faq.q3": "AI ใช้ key ของใคร และ key ถูกเก็บที่ไหน",
    "faq.a3": "ใช้ key ของคุณเอง ใส่ที่หน้า Settings เมื่อต้องการใช้ AI turn provider key ของคุณเก็บในเครื่องของคุณเองที่ `provider.credentials.json` (สิทธิ์ไฟล์ 0600) ไม่ผ่านเซิร์ฟเวอร์ของเรา",
    "faq.q4": "AXIS เสร็จสมบูรณ์หรือได้รับการรับรองแล้วหรือยัง",
    "faq.a4": "ยัง รายการนี้ยังเป็น pre-release และต้องอ่านคู่กับส่วนสถานะปัจจุบัน: การทดสอบกับผู้ใช้ภายนอก (E1) ยังไม่ผ่านเกณฑ์ และการรับรองอิสระของตัวแอปยังไม่ผ่าน อ่านเอกสารสถานะฉบับเต็มใน repo (`docs/STATUS.md`) เพื่อดูข้อจำกัดทั้งหมด",
    "faq.q5": "ใช้โมดูลของแผนกเพียงตัวเดียวโดยไม่ลงทั้งระบบได้ไหม",
    "faq.a5": "AXIS ออกแบบให้ department MCP ใช้แยกผ่าน MCP client ภายนอกได้โดยไม่ต้องพึ่ง CEO/Core MCP — โมดูลที่ต้องพึ่งพาอื่นจะประกาศไว้ และฟีเจอร์นั้นจะถูกปิดอย่างชัดเจนเมื่อไม่มีพึ่งพา",
    "ctaFinal.title": "เริ่มต้นใช้งาน",
    "ctaFinal.text": "เปิดแอปที่ `solocorp` แล้วไปที่หน้า Modules กดเปิดโมดูล Content Creator 1 คลิกก่อนเริ่มงานแรก ขั้นนี้ยังไม่ต้องใส่ key",
    "ctaFinal.button": "เริ่มต้นใช้งาน",
    "footer.brand": "AXIS",
    "footer.badgePreRelease": "Pre-release",
    "footer.captionDraft": "Draft — ยังไม่เผยแพร่",
    "footer.ariaNav": "นำทางท้ายหน้า",
    "footer.navHeading": "นำทางในหน้า",
    "footer.docsHeading": "เอกสารต้นทางใน repo",
    "footer.doc1": "สถานะปัจจุบันของระบบ (`docs/STATUS.md`)",
    "footer.doc2": "ชุดส่งมอบสำหรับผู้ใช้ใหม่ (`docs/rung1/OUTSIDER-KIT.md`)",
    "footer.doc3": "คู่มือเริ่มต้นใช้งาน (`QUICKSTART.md`)",
    "footer.doc4": "ทิศทางผลิตภัณฑ์ (`docs/prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md`)",
    "footer.contact": "นี่เป็นการเผยแพร่รอบแรก — ช่องทางติดต่อและข้อเสนอแนะจะประกาศพร้อมหน้าเว็บ (Owner ยืนยันภายหลัง)",
    "controls.theme.label": "ธีม",
    "controls.theme.light": "สว่าง",
    "controls.theme.dark": "มืด",
    "controls.theme.auto": "ตามระบบ",
    "controls.theme.aria": "สลับธีม",
    "controls.themeToggleToDark": "สลับไปโหมดมืด",
    "controls.themeToggleToLight": "สลับไปโหมดสว่าง",
    "controls.language.label": "ภาษา",
    "controls.language.th": "ไทย",
    "controls.language.en": "English",
    "controls.language.zh": "中文",
    "controls.language.aria": "เลือกภาษา"
  },
  "en": {
    "meta.title": "AXIS — Draft (not yet published)",
    "meta.description": "AXIS — Draft, not yet published · Pre-release · Local-first · Runs on your machine (127.0.0.1)",
    "a11y.skipLink": "Skip to content",
    "draft.banner": "Draft — not yet published · This page is viewable only on your machine (127.0.0.1) and is not yet a published web page",
    "brand.ariaBackToTop": "AXIS — back to top of page",
    "nav.ariaMain": "Main menu",
    "nav.menuButtonSr": "Navigation menu",
    "copy.ariaCopy": "Copy command",
    "live.copied": "Copied",
    "live.copyFallback": "Automatic copy failed. The text in the block is selected for you.",
    "nav.brand": "AXIS",
    "nav.badgePreRelease": "Pre-release",
    "nav.what": "What is AXIS",
    "nav.how": "How it works",
    "nav.who": "Who it is for",
    "nav.status": "Current status",
    "nav.faq": "FAQ",
    "nav.getStarted": "Get started",
    "hero.pill": "Pre-release · Local-first · Runs on your machine (127.0.0.1)",
    "hero.title": "One Axis, Multiple Identities.",
    "hero.lead": "A program on your machine that simulates an “organization” of AI agents — brief a task once, a department owns the work, and a real, re-checkable file comes back.",
    "hero.cta.primary": "Get started",
    "hero.cta.statusLink": "Read the actual status and limitations",
    "hero.codeCaption": "Download `solocorp-0.1.0-py3-none-any.whl` from Releases (v0.1.0-rung1) together with `SHA256SUMS` into the current folder, and check it with `sha256sum` against `SHA256SUMS` before installing — Python 3.10+, `pipx`, and an internet connection are required for installation (see the steps in Get started).",
    "stage.step1.title": "Brief the task",
    "stage.step1.text": "Brief the task once",
    "stage.step2.title": "Real file + SHA-256",
    "stage.step2.text": "The command returns the file path and the SHA-256 value of the first draft file.",
    "stage.step3.title": "Send for human review",
    "stage.step3.text": "This file is a scaffold that a person must complete/review before use, and it states `human_review_required: true`.",
    "stage.figcaption": "Example of how AXIS works — illustration only, not a real app screen or a real run result.",
    "what.eyebrow": "Overview",
    "what.title": "What is AXIS",
    "what.card1.title": "Every task has a clear owner",
    "what.card1.body": "AXIS is designed so that a department head owns the outcome of every task and a specialist does the work. Handoffs are structured and recorded. Commands and status flow between department heads, while files and data flow through the Central Bus (the system's central channel).",
    "what.card2.title": "Runs on your machine, uses your key",
    "what.card2.body": "The app runs on your own machine and binds to loopback by default — it does not need our cloud to run the app. You set up the provider (AI model provider) and enter your own API key on the Settings page — the app will not switch to another model on its own if you have not configured it.",
    "what.card3.title": "Does not just say “done” — you can see cost and evidence yourself",
    "what.card3.body": "Before running a task, the app reports an estimated cost from the configured price table — if the price is unknown, the app honestly shows `unknown` instead of guessing a number, and every task exports an evidence bundle (manifest, artifact, SHA-256, usage) that can be re-verified with `verify.sh`.",
    "how.eyebrow": "How it works",
    "how.title": "How it works",
    "how.step1.title": "Step 1 — Open the app and enable the first module",
    "how.step1.body": "Open the app with `solocorp`, go to the Modules page, and click once to enable the **Content Creator** module before starting your first task. No key is needed at this step.",
    "how.step2.title": "Step 2 — Run the first draft task",
    "how.step2.body": "Run the first-draft command, for example:",
    "how.step3.title": "Step 3 — Receive the real file and evidence, then have a person review it",
    "how.step3.body": "The command returns the file path and the SHA-256 value of the first draft file. Open that file and read it right away. This file is a scaffold that a person must complete/review before use; some parts may still be placeholders. If the Content Creator module is not yet enabled, the command stops with exit 1 and guidance to enable it on the MCP hub page — this is intended behaviour, not an error.",
    "how.step4.title": "Step 4 — Enter your own key when you want to use AI",
    "how.step4.body": "When you want an AI model to continue working, go to the Settings page and enter your own provider / model and API key. Before running a task that uses a model, the app shows the estimated cost first; if the price is unknown, it shows `unknown` instead of guessing a number.",
    "who.eyebrow": "Who it is for",
    "who.title": "Who it is for",
    "who.fit.title": "Suitable now",
    "who.fit.item1": "Solo workers or small teams already using AI agents who want to try installing AXIS on their own machine following the first-task steps on this page.",
    "who.fit.item2": "People who want to use their own provider and API key, and want to see the estimated cost before running a task that uses a model.",
    "who.fit.item3": "Users of an external MCP client who want to use just one department module — AXIS is designed so that a department MCP (a department module connected via MCP) can be used separately through an external MCP client without depending on CEO/Core MCP. Modules that depend on others declare that dependency, and the feature is clearly disabled when the dependency is absent.",
    "who.notFit.title": "Not suitable yet",
    "who.notFit.item1": "People who want a cloud/hosted system for multiple users or a team right away — it is currently local-first, for a single user on their own machine.",
    "who.notFit.item2": "People who want to pay or unlock a package now — there is no payment system in the current scope.",
    "who.notFit.item3": "People who expect to generate real images/videos inside the app now — this is not yet enabled in the current stage.",
    "status.eyebrow": "Actual status",
    "status.title": "Current status",
    "status.lead": "Read these two groups together before installing: what is done according to the status document, and what has not yet passed or does not yet exist.",
    "status.implemented.title": "Implemented (Implemented)",
    "status.implemented.item1": "AXIS has an implemented local-first SoloCorp app: the home, chat, modules, tasks, settings, and live pages on your own machine.",
    "status.implemented.item2": "Enable/disable department modules and view each module's connection status/health from the Modules page.",
    "status.implemented.item3": "You set up the provider and enter your own API key on the Settings page — the app will not switch to another model on its own if you have not configured it.",
    "status.implemented.item4": "The task path CEO → create task → call module → final status is implemented at the app level and tested — the app-level test uses a fake MCP client (a simulated module-connection program used in testing).",
    "status.implemented.item5": "The Content path was tested in real operation with a single provider (1 vendor) — the tested provider is `maxplus.ai` / `deepseek-v4-flash`.",
    "status.implemented.item6": "Before running a task, the app reports an estimated cost from the configured price table — if the price is unknown, the app honestly shows `unknown` instead of guessing a number.",
    "status.implemented.item7": "Every task exports an evidence bundle (manifest, artifact, SHA-256, usage) and can be re-verified with `verify.sh`.",
    "status.pending.title": "Not yet passed / not yet available (Pending)",
    "status.pending.item1": "This is pre-release software for trial users — we state current limitations openly instead of giving guarantees.",
    "status.pending.item2": "External-user testing (E1) has not yet passed its criteria — no external human has tested it yet.",
    "status.pending.item3": "Independent certification of the app has not yet passed — having an operational run is not independent certification (app-shell D3/D4 not yet passed).",
    "status.pending.item4": "The actually tested path uses a single provider and calls the `/chat/completions` endpoint — a gateway that only has `/responses` is not yet supported, so providers other than the actually tested path are not yet supported.",
    "status.pending.item5": "There is not yet a hosted service for multiple users, a payment system or module marketplace, use of all departments ready-to-use in the app, or a full-scale automation work pool.",
    "status.pending.item6": "Generating real images/videos inside the app is not yet enabled in the current stage.",
    "getStarted.eyebrow": "Start installation",
    "getStarted.title": "Get started",
    "getStarted.intro": "Python 3.10+, `pipx`, and an internet connection are required for installation — OpenCode, a repo, Docker, a GPU, and a user account are not required. A fresh install enables only `solocorp`, `central-bus`, and `cto`; click once on the Modules page to enable the Content Creator module before your first task, and enter your own provider key afterwards.",
    "getStarted.e1Line": "External-user testing (E1) has not yet passed its criteria.",
    "getStarted.codeLead": "After downloading and checking against `SHA256SUMS`, run this set of commands:",
    "getStarted.step1.title": "Step 1 — Prepare the package file and check it before installing",
    "getStarted.step1.body": "Download `solocorp-0.1.0-py3-none-any.whl` from Releases (v0.1.0-rung1) together with `SHA256SUMS`, and check with `sha256sum` that the file matches what is declared — do not unpack the `.whl` file yourself.",
    "getStarted.step2.title": "Step 2 — Install and open the app",
    "getStarted.step2.body": "Install with `pipx install ./solocorp-0.1.0-py3-none-any.whl`, then run `solocorp` to open the app at `http://127.0.0.1:8766` (on your machine only).",
    "getStarted.step3.title": "Step 3 — Enable the Content Creator module before the first task",
    "getStarted.step3.body": "Go to the Modules page (`/modules`) and click once to enable the Content Creator card (`content-creator`). Wait for the switch to show as connected before issuing a task.",
    "getStarted.step4.title": "Step 4 — Run the first task to get a real file",
    "getStarted.step4.body": "After enabling Content Creator, the `solocorp draft` command creates the first draft file without needing a key yet, and returns the file path together with its SHA-256 value — if the module is not yet enabled, the command stops with exit 1 and guidance to go to the MCP hub page (this is intended behaviour, not an error).",
    "getStarted.step5.title": "Step 5 — Enter your own provider key when you want to use AI",
    "getStarted.step5.body": "Go to the Settings page and enter your own provider later when you want to use AI. Your provider key is stored on your own machine at `provider.credentials.json` (file permissions 0600); it does not pass through our server.",
    "faq.title": "Frequently asked questions",
    "faq.q1": "Do I need an account or an AXIS server?",
    "faq.a1": "No. The program runs on your own machine, binds only to `127.0.0.1` by default, and your data stays on your machine.",
    "faq.q2": "Is the first draft file ready to publish right away?",
    "faq.a2": "Not yet. The first file is a scaffold that a person must complete/review before use, and the result states `human_review_required: true`. Some parts of the file may still be placeholders.",
    "faq.q3": "Whose key does the AI use, and where is the key stored?",
    "faq.a3": "Your own key. Enter it on the Settings page when you want to use AI. Your provider key is stored on your own machine at `provider.credentials.json` (file permissions 0600); it does not pass through our server.",
    "faq.q4": "Is AXIS complete or certified yet?",
    "faq.a4": "Not yet. This is still pre-release and must be read together with the Current status section: external-user testing (E1) has not yet passed its criteria, and independent certification of the app has not yet passed. Read the full status document in the repo (`docs/STATUS.md`) for all limitations.",
    "faq.q5": "Can I use just one department module without installing the whole system?",
    "faq.a5": "AXIS is designed so that a department MCP can be used separately through an external MCP client without depending on CEO/Core MCP — modules that depend on others declare that dependency, and the feature is clearly disabled when the dependency is absent.",
    "ctaFinal.title": "Get started",
    "ctaFinal.text": "Open the app with `solocorp`, go to the Modules page, and click once to enable the Content Creator module before your first task. No key is needed at this step.",
    "ctaFinal.button": "Get started",
    "footer.brand": "AXIS",
    "footer.badgePreRelease": "Pre-release",
    "footer.captionDraft": "Draft — not yet published",
    "footer.ariaNav": "Footer navigation",
    "footer.navHeading": "On this page",
    "footer.docsHeading": "Source documents in the repo",
    "footer.doc1": "Current system status (`docs/STATUS.md`)",
    "footer.doc2": "Delivery kit for new users (`docs/rung1/OUTSIDER-KIT.md`)",
    "footer.doc3": "Getting-started guide (`QUICKSTART.md`)",
    "footer.doc4": "Product direction (`docs/prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md`)",
    "footer.contact": "This is the first release round — contact and feedback channels will be announced together with the website (Owner to confirm later).",
    "controls.theme.label": "Theme",
    "controls.theme.light": "Light",
    "controls.theme.dark": "Dark",
    "controls.theme.auto": "System",
    "controls.theme.aria": "Switch theme",
    "controls.themeToggleToDark": "Switch to dark mode",
    "controls.themeToggleToLight": "Switch to light mode",
    "controls.language.label": "Language",
    "controls.language.th": "ไทย (Thai)",
    "controls.language.en": "English",
    "controls.language.zh": "Chinese (Simplified)",
    "controls.language.aria": "Select language"
  },
  "zh": {
    "meta.title": "AXIS — 草稿（尚未发布）",
    "meta.description": "AXIS — 草稿，尚未发布 · 预发布 · 本地优先 · 在您的电脑上运行 (127.0.0.1)",
    "a11y.skipLink": "跳转到内容",
    "draft.banner": "草稿 — 尚未发布 · 本页仅可在您的电脑上查看 (127.0.0.1)，尚不是正式发布的网页",
    "brand.ariaBackToTop": "AXIS — 返回页面顶部",
    "nav.ariaMain": "主菜单",
    "nav.menuButtonSr": "导航菜单",
    "copy.ariaCopy": "复制命令",
    "live.copied": "已复制",
    "live.copyFallback": "无法自动复制。已为您选中代码块中的文本。",
    "nav.brand": "AXIS",
    "nav.badgePreRelease": "预发布",
    "nav.what": "AXIS 是什么",
    "nav.how": "如何工作",
    "nav.who": "适用人群",
    "nav.status": "当前状态",
    "nav.faq": "常见问题",
    "nav.getStarted": "入门指南",
    "hero.pill": "预发布 · 本地优先 · 在您的电脑上运行 (127.0.0.1)",
    "hero.title": "One Axis, Multiple Identities.",
    "hero.lead": "在您电脑上运行的程序，它模拟 AI 智能体的“组织”——您只需简报一次任务，由部门负责该工作，并返回可复核的真实文件。",
    "hero.cta.primary": "开始使用",
    "hero.cta.statusLink": "查看实际状态与限制",
    "hero.codeCaption": "从 Releases (v0.1.0-rung1) 下载 `solocorp-0.1.0-py3-none-any.whl` 和 `SHA256SUMS` 到当前文件夹，并在安装前用 `sha256sum` 对照 `SHA256SUMS` 校验——安装需要 Python 3.10+、`pipx` 和互联网连接（见“入门指南”中的步骤）。",
    "stage.step1.title": "简报任务",
    "stage.step1.text": "只需简报一次任务",
    "stage.step2.title": "真实文件 + SHA-256",
    "stage.step2.text": "该命令将返回文件路径以及第一个草稿文件的 SHA-256 值。",
    "stage.step3.title": "交给人工审核",
    "stage.step3.text": "此文件是框架稿，必须由人工补充/审核后才能使用，并标注 `human_review_required: true`。",
    "stage.figcaption": "AXIS 工作流程示例——仅为示意图，不是真实的应用界面或真实运行结果。",
    "what.eyebrow": "概览",
    "what.title": "AXIS 是什么",
    "what.card1.title": "每项任务都有明确负责人",
    "what.card1.body": "AXIS 的设计是：每项工作由部门负责人对成果负责，由专家执行；交接有结构化记录。命令和状态在部门负责人之间流转，文件和数据则通过 Central Bus（系统的中央通道）流转。",
    "what.card2.title": "在您的电脑上运行，使用您的密钥",
    "what.card2.body": "该应用在您自己的电脑上运行，默认绑定到 loopback——运行该应用无需依赖我们的云。您在 Settings 页面设置 provider（AI 模型提供方）并输入您自己的 API key——除非您已设置，否则该应用不会自行切换到其他模型。",
    "what.card3.title": "不空口说“完成”——您可以亲自查看成本与证据",
    "what.card3.body": "运行任务前，该应用会根据已配置的价格表报告估算成本——如果不知道价格，该应用会如实显示 `unknown`，而不是猜一个数字；每项任务都会导出 evidence bundle（证据文件集：manifest、artifact、SHA-256、usage），可通过 `verify.sh` 再次验证其正确性。",
    "how.eyebrow": "工作方式",
    "how.title": "如何工作",
    "how.step1.title": "第 1 步——打开应用并启用第一个模块",
    "how.step1.body": "用 `solocorp` 打开应用，前往 Modules 页面，单击一次启用 **Content Creator** 模块，然后再开始您的第一项任务。此步骤尚不需要密钥。",
    "how.step2.title": "第 2 步——下达第一份草稿任务",
    "how.step2.body": "运行第一份草稿命令，例如：",
    "how.step3.title": "第 3 步——接收真实文件与证据，再交给人工审核",
    "how.step3.body": "该命令会返回文件路径和第一个草稿文件的 SHA-256 值。立即打开该文件阅读。此文件是框架稿，必须由人工补充/审核后才能使用，部分内容可能仍为 placeholder。如果尚未启用 Content Creator 模块，该命令会以 exit 1 停止，并提示您去 MCP hub 页面启用——这是预期的行为，不是错误。",
    "how.step4.title": "第 4 步——需要使用 AI 时输入您自己的密钥",
    "how.step4.body": "当您需要 AI 模型继续工作时，前往 Settings 页面输入您自己的 provider / model 和 API key。在运行需要使用模型的任务之前，该应用会先显示估算成本；如果不知道价格，则显示 `unknown`，而不是猜一个数字。",
    "who.eyebrow": "适用人群",
    "who.title": "适用人群",
    "who.fit.title": "目前适合",
    "who.fit.item1": "已经在使用的 AI agents 的个人工作者或小团队，并希望按照本页的第一个任务步骤，在自己的电脑上尝试安装 AXIS。",
    "who.fit.item2": "希望使用自己的 provider 和 API key，并希望在运行需要使用模型的任务之前看到估算成本的人。",
    "who.fit.item3": "希望只使用单个部门模块的外部 MCP client 用户——AXIS 的设计是：department MCP（通过 MCP 连接的部门模块）可通过外部 MCP client 单独使用，无需依赖 CEO/Core MCP。依赖其他模块的模块会予以声明，且在缺少依赖时该功能会被明确禁用。",
    "who.notFit.title": "目前不适合",
    "who.notFit.item1": "希望立即获得供多位用户或团队使用的云端/托管系统的人——目前它是本地优先的，仅供单个用户在自己的电脑上使用。",
    "who.notFit.item2": "希望现在就付费或解锁套餐的人——当前范围内尚无支付系统。",
    "who.notFit.item3": "希望现在就能在应用内生成真实图像/视频的人——当前阶段尚未启用此功能。",
    "status.eyebrow": "实际状态",
    "status.title": "当前状态",
    "status.lead": "安装前请一并阅读这两组内容：根据状态文档已完成的内容，以及尚未通过或尚不存在的内容。",
    "status.implemented.title": "已实现（Implemented）",
    "status.implemented.item1": "AXIS 已实现本地优先的 SoloCorp 应用：您自己电脑上的 home、chat、modules、tasks、settings 和 live 页面。",
    "status.implemented.item2": "可在 Modules 页面启用/停用部门模块，并查看每个模块的连接状态/健康状况。",
    "status.implemented.item3": "您在 Settings 页面设置 provider 并输入您自己的 API key——除非您已设置，否则该应用不会自行切换到其他模型。",
    "status.implemented.item4": "CEO → 创建 task → 调用模块 → 最终状态 这条任务路径已在应用层面实现并完成测试——应用层测试使用 fake MCP client（测试中模拟模块连接的程序）。",
    "status.implemented.item5": "Content 路径已与单个提供方（1 vendor）进行真实运行测试——测试的提供方为 `maxplus.ai` / `deepseek-v4-flash`。",
    "status.implemented.item6": "运行任务前，该应用会根据已配置的价格表报告估算成本——如果不知道价格，该应用会如实显示 `unknown`，而不是猜一个数字。",
    "status.implemented.item7": "每项任务都会导出 evidence bundle（manifest、artifact、SHA-256、usage），并可通过 `verify.sh` 再次验证。",
    "status.pending.title": "尚未通过 / 尚不存在（Pending）",
    "status.pending.item1": "这是供试用用户使用的预发布软件——我们公开列明当前限制，而非作出保证。",
    "status.pending.item2": "外部用户测试 (E1) 尚未通过其标准——尚无外部人员进行测试。",
    "status.pending.item3": "该应用的独立认证尚未通过——有一次 operational run 并不等于独立认证（app-shell D3/D4 尚未通过）。",
    "status.pending.item4": "真实测试路径使用单个提供方，并调用 `/chat/completions` 端点——仅有 `/responses` 的 gateway 尚不受支持，因此实际测试路径之外的其他 provider 尚不受支持。",
    "status.pending.item5": "尚无面向多位用户的托管服务、支付系统或模块市场、应用内全部部门开箱即用的功能，也没有完整规模的自动化工作池。",
    "status.pending.item6": "在应用内生成真实图像/视频的功能在当前阶段尚未启用。",
    "getStarted.eyebrow": "开始安装",
    "getStarted.title": "入门指南",
    "getStarted.intro": "安装需要 Python 3.10+、`pipx` 和互联网连接——不需要 OpenCode、repo、Docker、GPU 或用户账户。全新安装仅启用 `solocorp`、`central-bus`、`cto`；请在 Modules 页面单击一次启用 Content Creator 模块，然后再开始第一项任务，之后再输入您自己的 provider key。",
    "getStarted.e1Line": "外部用户测试 (E1) 尚未通过其标准。",
    "getStarted.codeLead": "下载并对照 `SHA256SUMS` 校验后，再运行这组命令：",
    "getStarted.step1.title": "第 1 步——准备软件包文件，并在安装前校验",
    "getStarted.step1.body": "从 Releases (v0.1.0-rung1) 下载 `solocorp-0.1.0-py3-none-any.whl` 和 `SHA256SUMS`，用 `sha256sum` 校验文件是否与公布的一致——不要自行解压 `.whl` 文件。",
    "getStarted.step2.title": "第 2 步——安装并打开应用",
    "getStarted.step2.body": "使用 `pipx install ./solocorp-0.1.0-py3-none-any.whl` 安装，然后运行 `solocorp`，在 `http://127.0.0.1:8766` 打开应用（仅在您的电脑上）。",
    "getStarted.step3.title": "第 3 步——在第一项任务前启用 Content Creator 模块",
    "getStarted.step3.body": "前往 Modules 页面 (`/modules`)，单击一次启用 Content Creator 卡片 (`content-creator`)。在下达任务前，请等待开关变为已连接。",
    "getStarted.step4.title": "第 4 步——下达第一项任务以获得真实文件",
    "getStarted.step4.body": "启用 Content Creator 后，`solocorp draft` 命令无需密钥即可创建第一个草稿文件，并返回文件路径及其 SHA-256 值——如果尚未启用该模块，该命令会以 exit 1 停止，并提示前往 MCP hub 页面（这是预期的行为，不是错误）。",
    "getStarted.step5.title": "第 5 步——需要使用 AI 时输入您自己的 provider key",
    "getStarted.step5.body": "前往 Settings 页面，在需要使用 AI 时再输入您自己的 provider。您的 provider key 存储在您自己电脑上的 `provider.credentials.json`（文件权限 0600），不会经过我们的服务器。",
    "faq.title": "常见问题",
    "faq.q1": "我需要账户或 AXIS 服务器吗？",
    "faq.a1": "不需要。该程序在您自己的电脑上运行，默认仅绑定 `127.0.0.1`，您的数据保存在您的电脑上。",
    "faq.q2": "第一个草稿文件可以直接发布吗？",
    "faq.a2": "还不能。第一个文件是框架稿，必须由人工补充/审核后才能使用，结果中标注了 `human_review_required: true`，文件中的部分内容可能仍为 placeholder。",
    "faq.q3": "AI 使用谁的密钥，密钥存储在哪里？",
    "faq.a3": "使用您自己的密钥。在需要使用 AI 时，在 Settings 页面输入。您的 provider key 存储在您自己电脑上的 `provider.credentials.json`（文件权限 0600），不会经过我们的服务器。",
    "faq.q4": "AXIS 完成了吗？获得认证了吗？",
    "faq.a4": "还没有。本版本仍为预发布，必须结合“当前状态”一节阅读：外部用户测试 (E1) 尚未通过其标准，该应用的独立认证尚未通过。请阅读 repo 中的完整状态文档 (`docs/STATUS.md`) 以了解全部限制。",
    "faq.q5": "可以只使用单个部门模块而不安装整个系统吗？",
    "faq.a5": "AXIS 的设计是：department MCP 可通过外部 MCP client 单独使用，无需依赖 CEO/Core MCP——依赖其他模块的模块会予以声明，且在缺少依赖时该功能会被明确禁用。",
    "ctaFinal.title": "开始入门",
    "ctaFinal.text": "用 `solocorp` 打开应用，前往 Modules 页面，单击一次启用 Content Creator 模块，然后再开始您的第一项任务。此步骤尚不需要密钥。",
    "ctaFinal.button": "开始使用",
    "footer.brand": "AXIS",
    "footer.badgePreRelease": "预发布",
    "footer.captionDraft": "草稿——尚未发布",
    "footer.ariaNav": "页脚导航",
    "footer.navHeading": "本页导航",
    "footer.docsHeading": "repo 中的源文档",
    "footer.doc1": "系统当前状态 (`docs/STATUS.md`)",
    "footer.doc2": "面向新用户的交付套件 (`docs/rung1/OUTSIDER-KIT.md`)",
    "footer.doc3": "入门指南 (`QUICKSTART.md`)",
    "footer.doc4": "产品方向 (`docs/prds/PRD-SOLOCORP-LOCAL-FIRST-MCP-APP-MVP-v1.0.md`)",
    "footer.contact": "这是第一轮发布——联系方式和反馈渠道将随网站一同公布（Owner 待确认）。",
    "controls.theme.label": "主题",
    "controls.theme.light": "浅色",
    "controls.theme.dark": "深色",
    "controls.theme.auto": "跟随系统",
    "controls.theme.aria": "切换主题",
    "controls.themeToggleToDark": "切换到深色模式",
    "controls.themeToggleToLight": "切换到浅色模式",
    "controls.language.label": "语言",
    "controls.language.th": "泰语",
    "controls.language.en": "英文（English）",
    "controls.language.zh": "中文（简体）",
    "controls.language.aria": "选择语言"
  }
}
```
