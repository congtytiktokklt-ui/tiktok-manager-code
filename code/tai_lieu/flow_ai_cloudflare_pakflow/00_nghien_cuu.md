# Nghiên cứu: Google Flow Agent, Cloudflare Code Mode & PakFlow

**Ngày:** 11/12/2026 (M2)
**Người yêu cầu:** "bạn có biết con AI của flow này không? ... nghiên cứu code mode của Cloudflare ... PakFlow khá kì lạ ... đánh giá kĩ và mở rộng tính năng"
**Phạm vi:** đọc tài liệu chính thức + mã nguồn mở + kiểm tra app PakFlow trên máy + thử thật 6 clip Flow.
**Quy ước:** "Đã kiểm" = có nguồn hoặc đã chạy thật; "Chưa kiểm" = suy luận/nguồn phụ; "Giả thuyết" = cần thí nghiệm.

---

## 0. Trả lời ngắn (TL;DR)

1. **Con AI trong ảnh là Google Flow Agent (Gemini), không phải AI của PakFlow.** PakFlow chỉ bán quyền dùng Google Flow (acc Google của họ) + credit nội bộ; Flow Agent là tính năng của Google chạy trong `flow.google.com`.
2. **Điều khiển sâu được như nó?** Ở tầng giao diện/workspace: **có** — qua Chrome DevTools Protocol (CDP) hoặc MSAA, ta đọc/click/rename/tạo collection/tải file/batch generate được. Ở tầng model: **không** — không có API công khai cho Flow Agent, không gọi được "bộ não" Gemini của nó. Ta có thể bù bằng một lớp LLM riêng (Code Mode) để lập kế hoạch.
3. **Chạy việc lớn/dài?** **Có**, nếu có queue + checkpoint + resume + budget. Hiện script PakFlow mới chạy 1 danh sách tuần tự, chưa resume/ngân sách; cần nâng cấp. Cloudflare Agents/Workflows phù hợp khi cần 24/7, nhiều máy, hoặc giám sát từ xa.
4. **Cloudflare Code Mode** là pattern rất đáng dùng: thay vì đưa hàng trăm tool cho LLM, chỉ đưa 1 tool `codemode`; LLM viết code gọi API, chỉ trả kết quả cuối về model. Cloudflare đo được **1,17 triệu token → ~1.000 token (giảm 99,9%)** cho API 2.500+ endpoint. Đây là cách tiết kiệm quota/context mạnh nhất.
5. **PakFlow là hàng xám, không phải công cụ bình thường:** website xác nhận bán gói 25.000/45.000 credit cho 20/30 ngày, 1 thiết bị, extension "sync" cookie Google từ server của họ; app desktop chèn JS vào Flow để che email Google và thay credit thật bằng số dư PakFlow. Rủi ro: Google khoá acc, lộ session, phụ thuộc reseller, app tự cập nhật JS từ xa. **Không nên xây việc kinh doanh cốt lõi trên PakFlow.**
6. **Khuyến nghị:** dùng **acc Google AI Pro/Ultra của chính bạn** + một MCP Google Flow mã nguồn mở (`gflow-cli` hoặc `flow-mcp`) trên profile Chrome riêng; thêm lớp Code Mode + queue/checkpoint; chỉ dùng PakFlow làm kênh thử/chi phí thấp ngắn hạn.

---

## 1. Google Flow Agent — "con AI trong ảnh" là gì?

### 1.1 Xác nhận
- Google ra mắt **Google Flow Agent** tại I/O 2026 (19–20/05/2026), "built with Gemini models", có mặt toàn cầu cho người dùng Flow. Nguồn: blog Google "New agents, mobile apps and Gemini Omni for Google Flow" và "100 things we announced at I/O 2026".
- Tính năng chính (theo Google):
  - Lập kế hoạch nhiều bước, hiểu ngữ cảnh project.
  - Brainstorm, gợi ý thoại/cốt truyện.
  - Tạo nhiều biến thể cùng lúc (batch generate).
  - **Batch edit** hàng loạt asset.
  - **Sắp xếp asset vào Collection** và **tự đặt tên lại** (rename) — đúng việc trong ảnh: đổi 24 clip thành `01 ColdOpen... 24...`, hỏi có đổi tiếp 10 clip 25–34 không.
- Giới hạn (theo Google Support "Use the Google Flow Agent"):
  - **Câu hỏi cho Agent không tốn credit Flow**, nhưng mỗi gói Google AI có **giới hạn số query/ngày**; Ultra được nhiều hơn Pro.
  - **Media do Agent tạo vẫn tốn credit Flow** như bấm tay.
  - Agent chỉ làm việc trong project Flow đang mở; không phải agent đa dụng, không có API công khai.

### 1.2 Vì sao nó "khá kì lạ"
- Nó là **agent thật** (Gemini + tool nội bộ của Flow), không phải chatbot tư vấn. Nó có quyền đọc/ghi asset trong project.
- Nó **không tốn credit** cho câu hỏi, nên có thể dùng làm "người lập kế hoạch" miễn phí (trong hạn mức ngày), rồi để script của ta **thực thi** phần tốn credit.
- Nó bị giới hạn bởi UI Google và chính sách Google; không thể "dạy" nó chạy ngoài project hoặc gọi API riêng.

### 1.3 Ta điều khiển sâu được đến đâu?
| Tầng | Làm được? | Cách |
|---|---|---|
| Đọc project/media/collection | Có | CDP/DOM hoặc MSAA |
| Rename asset, tạo collection, kéo thả | Có | CDP/DOM (chính xác hơn MSAA) |
| Generate video/image, chọn model/tỉ lệ/giây | Có | CDP/MCP hoặc MSAA (đã chạy thật) |
| Tải file gốc/1080p/upscale | Có | MCP/CDP (dùng session đã đăng nhập) |
| Chat với Flow Agent, gửi prompt cho nó | Có | CDP (click/type vào panel), nhưng phụ thuộc UI |
| Gọi model Gemini của Flow Agent trực tiếp | **Không** | Không có API công khai |
| Bộ nhớ project/ngữ cảnh của Flow Agent | **Không** (trừ khi tự xây context store) | Cần LLM + DB riêng |
| Chạy ngoài Google Flow (project khác, máy khác) | Có, nhưng phải tự orchestrate | Queue + runner |

**Kết luận:** ta có thể **làm mọi thao tác workspace** như Flow Agent, thậm chí ổn định và hàng loạt hơn; nhưng không thể "nhập" vào model của nó. Muốn có "bộ não" tương đương, ta dùng LLM riêng (Gemini/Claude/Codex) + Code Mode + context store.

### 1.4 Các MCP Google Flow mã nguồn mở đã chứng minh điều này
Đây là các dự án cộng đồng (không phải Google), dùng **Chrome session của bạn**:

| Dự án | Cách chạy | Điểm mạnh | Hạn chế |
|---|---|---|---|
| `ffroliva/gflow-cli` (2k★, MIT, PyPI) | CLI + MCP 37 tool + HTTP; browser chỉ để mint reCAPTCHA, phần lớn gọi HTTP trực tiếp | Nhiều tool nhất: generate video/image, extend, chain, character, upscale, caption, assemble, batch, credit cap, `--no-spend`, resume, OpenAI-compatible image endpoint | Dùng session cookie + HTTP trực tiếp → rủi ro Google hơn; UI có thể đổi |
| `GTAI-1/flow-mcp` (1,2k★) | MCP + control panel; Chrome riêng qua CDP | Batch ảnh Agent mode (50 scene, 0 credit), character, narration, caption, assemble, credit cap, resume, Windows | README ghi Windows "chưa chạy trên PC thật"; vẫn là automation |
| `ParkSangGwon/google-flow-mcp` (19★, MIT) | MCP 11 tool; Chrome riêng cổng 9333 | Gọn, có dry-run, job record, resume, scene builder, `flow_inspect` | Ít tool hơn; tiếng Hàn/Anh |
| `google-flow-mcp` (hainguyen-keyti) | MCP | Điều khiển Flow agent, video/image, batch | Mới, ít thông tin |

**Ý nghĩa:** không cần tự viết lại toàn bộ. Ta có thể:
- Dùng `gflow-cli` nếu cần nhiều tool + batch + credit cap (khuyến nghị cho acc riêng).
- Dùng `flow-mcp` nếu muốn control panel + batch ảnh Agent mode.
- Giữ script MSAA hiện tại cho PakFlow desktop (đã chạy thật 6 clip) làm phương án dự phòng.

**Cảnh báo:** các MCP này dùng session Google của bạn. Nếu trỏ vào session PakFlow (acc của họ), có thể vi phạm điều khoản PakFlow/Google và bị họ phát hiện (privacy policy của PakFlow nói họ chống "automated credential scraping"). Chỉ nên dùng với **acc Google của chính bạn**.

### 1.5 So sánh nhanh: Flow Agent vs script của ta
| Việc | Flow Agent | Script/MSAA hiện tại | MCP/CDP tương lai |
|---|---|---|---|
| Hiểu yêu cầu bằng tiếng Việt | Có | Không (phải viết prompt) | Có nếu thêm LLM |
| Rename 24 clip | Có (query free) | Chưa (mới generate/download) | Có, chính xác + log |
| Tạo collection/kéo thả | Có | Chưa | Có |
| Batch generate 5–50 clip | Có (tốn credit) | Có (tuần tự) | Có (queue + credit cap) |
| Resume sau crash | Không rõ | Chưa | Có (job record) |
| Chạy 24/7 | Không | Không | Có (queue/Cloudflare) |
| Kiểm soát chi phí | Yếu | Trung bình | Tốt (credit cap, dry-run) |
| Rủi ro ban | Thấp (chính chủ) | Trung bình (PakFlow) | Trung bình (automation) |

---

## 2. Cloudflare Code Mode — cách làm việc lớn, dài, tiết kiệm quota

### 2.1 Code Mode là gì?
- Thay vì đưa **từng tool** cho LLM (mỗi tool là một schema + một vòng gọi), ta đưa **một tool duy nhất** `codemode` (hoặc `execute`).
- LLM viết **code** (TypeScript/JavaScript) gọi các API/tool đã được bọc thành SDK có type; code chạy trong **sandbox isolate**; chỉ **kết quả cuối** (hoặc log) quay về model.
- Code trở thành **kế hoạch thực thi** (plan): vòng lặp, rẽ nhánh, lọc, gộp nhiều call, xử lý lỗi — tất cả trong một lần chạy.

### 2.2 Con số tiết kiệm (nguồn chính thức)
- Cloudflare API có **2.500+ endpoint**. Nếu bọc thành MCP tool thông thường: **~1,17 triệu token** chỉ để mô tả tool — nhiều hơn cả context window của model mạnh nhất.
- Code Mode server-side: chỉ còn **2 tool** (`search`, `execute`) và **~1.000 token**; giảm **99,9%** input token. Nguồn: blog Cloudflare "Code Mode: give agents an entire API in 1,000 tokens" (20/02/2026).
- Một số bài khác đo mức giảm 81% tùy bộ tool; con số 99,9% là trường hợp API cực lớn.
- Vì footprint **cố định**, thêm bao nhiêu endpoint cũng không tăng context.

### 2.3 Cách hoạt động (bản durable)
- `search()`: tìm connector/method/snippet theo nhu cầu; trả về **đường dẫn + mô tả ngắn**, không trả toàn bộ schema.
- `describe(path)`: trả type chi tiết cho đúng method cần dùng.
- `execute(code)`: chạy code trong isolate; connector call đi qua RPC về host; host kiểm soát approval/log/replay.
- **Approval**: method nguy hiểm (tiêu tiền, ghi dữ liệu) có thể đánh dấu `requiresApproval`; code dừng ở đó, chờ người duyệt, rồi **replay** phần đã chạy (không chạy lại việc đã làm).
- **Rollback**: method có `revert` thì có thể hoàn tác (compensation).
- **Snippets**: lưu code đã chạy thành recipe tái dùng; model tìm lại bằng `search`.
- **Durable runtime**: execution log, pending approvals, snippets lưu trong SQLite của Durable Object; sống qua hibernation.
- **Giới hạn**: mỗi value replay tối đa **1.000.000 ký tự**; quá thì lưu file/DB và trả reference; `Date.now()/Math.random()` phải bọc `codemode.step()` để replay ổn định.
- **Sandbox**: không có `require`, `process`, không internet mặc định; chỉ có connector được cấp; API key nằm ở host, không lộ vào code.

### 2.4 Việc dài/lớn trên Cloudflare
- **Durable Objects**: agent là entity bền, state lưu SQLite, ngủ khi rảnh (không tốn compute), tỉnh dậy khi có request/alarm/email/webhook. Phù hợp agent sống ngày/tuần/tháng.
- **Schedules**: cron/interval/delayed, lưu trong SQLite, sống qua restart.
- **Fibers**: `runFiber()` + `stash()` để checkpoint; crash thì `onFiberRecovered()` chạy lại từ checkpoint. `startFiber()` để nhận job bền, có idempotency key, trạng thái, hủy.
- **Workflows**: pipeline nhiều bước, retry từng bước, chạy dài; Agents gọi `runWorkflow()`. Giới hạn/pricing: free 3.000 step/ngày; paid 500.000 step/tháng + $0,80/100.000 step; số step tối đa 1.024 (free) / 10.000–25.000 (paid). Mỗi step có thể chạy dài (giới hạn CPU), không phải "30 phút cứng" cho toàn workflow.
- **Sub-agents**: agent cha giao việc cho agent con, mỗi con có state/schedule/fiber riêng.
- **Plan as durability**: lưu plan `{goal, steps, currentStep}` vào state; restart thì nhìn plan để biết đang ở đâu — không cần replay cả cuộc hội thoại.
- **Context reconstruction**: sau thời gian chờ dài, chỉ cần plan + kết quả bước trước, không gửi lại toàn bộ lịch sử → tiết kiệm token.

### 2.5 Áp dụng cho bài toán Flow/PakFlow
Có 3 kiến trúc, chọn theo quy mô:

**A. Local-only (khuyến nghị bắt đầu)**
```
Prompt list / plan (SQLite/JSON)
  -> Python/PowerShell orchestrator
  -> CDP/MCP (gflow-cli, flow-mcp) hoặc MSAA (PakFlow desktop)
  -> download -> data/video_flow -> TikTok queue
  -> checkpoint sau mỗi clip, resume khi crash
```
- Ưu: đơn giản, không phí Cloudflare, chạy trên máy có Chrome/session.
- Nhược: máy phải bật; không 24/7 nếu mất điện/ngủ; khó giám sát từ xa.
- Đã có: `scripts/pakflow_auto.ps1` (MSAA, 6 clip thật). Cần thêm resume/budget/queue.

**B. Cloudflare coordinator + local runner (khi cần 24/7/nhiều máy)**
```
Cloudflare Worker / Durable Object (plan, state, approval)
  -> Workflow (multi-step, retry)
  -> Queue / alarm
  -> Local runner (Windows) poll qua HTTPS/Cloudflare Tunnel
  -> CDP/MCP/Flow -> download -> R2/D1 (metadata)
  -> báo lại Worker
```
- Ưu: state bền, schedule, retry, approval, giám sát web; local runner chỉ cần poll.
- Nhược: phải viết Worker + tunnel + auth; thêm độ phức tạp; step billing.
- Phù hợp nếu có nhiều máy/acc, hoặc muốn điều khiển từ xa/điện thoại.

**C. Hybrid**
- Local queue + Cloudflare Cron/Worker chỉ để đánh thức/giám sát; job nặng vẫn chạy local.
- Đơn giản hơn B, đủ cho 1–2 máy.

### 2.6 Playbook tiết kiệm quota (5 loại quota khác nhau)
| Quota | Cách tiết kiệm |
|---|---|
| **Token LLM** (Cloudflare/Claude/Gemini) | Code Mode: 1 tool, code là plan; `search/describe` thay vì nạp hết schema; chỉ trả summary; cache; batch trong code; không gửi lại lịch sử; dùng model rẻ cho việc lặp |
| **Flow Agent query/ngày** | Dùng Flow Agent cho việc lập kế hoạch/rename/collection (không tốn credit); đừng bắt nó generate từng clip; script làm phần lớn |
| **Flow credit** (video) | Chọn Veo 3.1 Lite (rẻ nhất), 4s/6s/8s, 720p; dry-run/credit cap trước khi generate; ưu tiên ảnh (0 credit) để thử bố cục; chỉ upscale khi cần |
| **PakFlow credit** | Theo dõi credit trước/sau mỗi mẻ; không chạy mù; dừng khi gần hết; 1 device |
| **Cloudflare step** | Gộp nhiều việc vào 1 step; tránh step quá nhỏ; dùng free tier 3.000 step/ngày; chỉ dùng Workflows khi cần retry/durability |

### 2.7 Ví dụ Code Mode cho Flow (pseudo-code)
```ts
// Model chỉ thấy 1 tool codemode; code dưới đây chạy trong sandbox.
async () => {
  const jobs = await db.getPendingJobs(); // connector "db"
  const results = [];
  for (const job of jobs.slice(0, 5)) {
    const before = await flow.credits();          // đọc credit
    if (before < job.maxCredits) { results.push({id: job.id, skip: "credit"}); continue; }
    const media = await flow.generateVideo({    // connector "flow" -> MCP local
      prompt: job.prompt, model: "veo-3.1-lite",
      aspect: "9:16", duration: 8, dryRun: false
    });
    const file = await flow.download(media.id);
    await db.markDone(job.id, file);
    results.push({id: job.id, file, creditsUsed: before - await flow.credits()});
  }
  return { done: results.length, results }; // chỉ summary về model
}
```
- Model không thấy DOM, không thấy 37 tool schema, không thấy từng ảnh; chỉ thấy kết quả cuối.
- Nếu một job lỗi, code bắt lỗi và trả `{id, error}`; không cần một vòng LLM cho mỗi job.

---

## 3. PakFlow — đánh giá kĩ

### 3.1 Nó là gì (theo chính website)
- `flowbypak.com`: nền tảng của **Aivrasol Softwares / Flow by Pak**, tự mô tả "Pakistan-based", bán quyền dùng **Google Flow (Veo 3.1)**.
- Gói: **Pro 25.000 credit / 20 ngày**, **Max 45.000 credit / 30 ngày**, **Free 2.000 credit / 2 giờ**; **1 thiết bị tại một thời điểm**; bán qua "authorized resellers".
- Tính năng quảng cáo: extension Chrome "1-click sync", cloud project vault, desktop app, mobile app, parallel generations (2x/3x), 16:9/9:16/1:1...
- Đây là **dịch vụ bán lại quyền truy cập**, không phải Google và không phải công cụ tạo video độc lập.

### 3.2 Kỹ thuật (đã kiểm tra trên máy)
- Desktop app là **Electron**, dùng `WebContentsView` mở `flow.google.com`; chèn `flow-main.js` + `credit-tracker-main.js` vào **MAIN world** bằng `webFrame.executeJavaScript`.
- App **che email acc Google** đang đăng nhập ("hide the PakFlow login email in Google's account menu") và **thay số credit thật của Google bằng số dư PakFlow** ("Mask Google Account dialog's real credits -> real PakFlow user balance").
- App chặn cờ debug: `--remote-debugging-port`, `--inspect`, `--inspect-brk`, `--remote-debugging-pipe`, `--js-flags`.
- Có `pakflow-vault.bin` (vault mã hóa), `Partitions/pakflow_studio` (session Google), chọn "Server 5", "Proxy: OFF", gói "ULTRA".
- Hỗ trợ cả **Google Flow** và **Nano Banana** (ảnh).
- Website/privacy policy xác nhận: extension/app **lấy cookie/session từ server PakFlow** và gắn vào `flow.google.com`, `labs.google`, `aisandbox-pa.googleapis.com`; thu device ID, IP, credit telemetry; chống "automated credential scraping"; 1 device.

### 3.3 Rủi ro (xếp theo mức)
| Rủi ro | Mức | Vì sao |
|---|---|---|
| Google khoá acc | **Cao** | Chia sẻ/bán acc Google, dùng cookie từ server khác, automation; vi phạm điều khoản Google |
| Mất credit/reseller biến mất | **Cao** | Credit là số dư nội bộ PakFlow, không phải credit Google; không có bảo vệ người mua |
| Lộ session/cookie | **Cao** | Session Google do PakFlow cấp/nuôi; họ có thể đổi/thu hồi; app nhận JS từ xa |
| App tự cập nhật/chèn mã | **Trung bình–cao** | App unsigned, hot-patch JS từ `flowbypak.com`, không kiểm chứng |
| Bị phát hiện automation | **Trung bình** | Privacy policy nói chống scraping; 1 device; server/proxy có thể thấy pattern |
| UI đổi → script gãy | **Trung bình** | Phụ thuộc tên nút/role của Flow/PakFlow |
| Pháp lý/điều khoản | **Trung bình–cao** | Bán lại quyền truy cập acc Google là vùng xám; có thể ảnh hưởng tài khoản Google cá nhân |

### 3.4 Có nên "mở rộng tính năng với nó"?
**Có, nhưng chỉ mở rộng bên ngoài app**, không sửa app:
- Queue + resume + budget cho generation.
- Project organizer: rename clip, tạo collection, sắp xếp — làm qua CDP/DOM hoặc MSAA.
- Batch ảnh Nano Banana (0 credit ảnh, theo Google) để thử bố cục trước khi tốn credit video.
- Credit monitor: đọc số dư trên thanh trên (OCR/DOM) trước/sau mỗi mẻ; dừng khi thấp.
- Export sang TikTok: đổi tên, caption, đưa vào hàng đăng.
- Multi-project template: mỗi chủ đề 1 project, đặt tên theo mã.
- Báo cáo: log ai/ngày/credit/thời gian/lỗi.

**Không làm:**
- Trích cookie/vault, patch credit tracker, bypass 1-device, clone/white-label.
- Chạy volume cực lớn trên acc PakFlow (dễ bị flag).
- Dùng PakFlow làm nguồn duy nhất cho việc kinh doanh dài hạn.

### 3.5 Đánh giá tổng
- **Điểm mạnh:** rẻ hơn tự mua Google AI Pro/Ultra (nếu chỉ cần ít video), có sẵn credit, extension tiện, hỗ trợ 9:16/16:9, có desktop app.
- **Điểm yếu:** hàng xám, acc không phải của bạn, credit không phải của Google, 1 device, app đóng, rủi ro bảo mật, có thể bị khoá bất cứ lúc nào.
- **Kết luận:** dùng để **thử/nghiên cứu/ngắn hạn** thì được; **không** dùng làm nền tảng sản xuất lâu dài. Nếu cần scale, chuyển sang acc Google của bạn + MCP mã nguồn mở hoặc API chính thức.

---

## 4. Khuyến nghị kiến trúc & lộ trình

### 4.1 Chọn đường dài
| Phương án | Chi phí | Độ ổn định | Rủi ro | Phù hợp |
|---|---|---|---|---|
| **PakFlow + MSAA (hiện tại)** | Theo gói PakFlow | Trung bình | Cao (acc người khác) | Thử, volume nhỏ |
| **Acc Google AI Pro + gflow-cli/flow-mcp** | ~$19,99/tháng (Pro) hoặc $99,99–$199,99 (Ultra) + credit | Cao | Trung bình (automation ToS) | Sản xuất chính, 1–2 máy |
| **Veo/Gemini API chính thức** | Trả theo giây/video | Cao nhất | Thấp (hợp lệ) | Scale lớn, cần API/SLA |
| **Cloudflare + local runner** | Workers/Workflows + điện máy | Cao (24/7) | Trung bình | Nhiều máy/acc, điều khiển từ xa |

### 4.2 Lộ trình đề xuất
**Giai đoạn 0 (hôm nay) — đã có:**
- Script MSAA PakFlow chạy thật 6 clip, tải về `data/video_flow`, log/JSON.
- Việc còn thiếu: resume, budget, queue, project organizer.

**Giai đoạn 1 (1–2 ngày) — thử acc riêng + MCP:**
- Mua/thử **Google AI Pro** (hoặc dùng acc đã có) — không dùng acc chính nếu lo ban.
- Tạo **profile Chrome riêng** (không dùng profile hàng ngày), đăng nhập Google, mở Flow.
- Cài `gflow-cli` (khuyến nghị) hoặc `flow-mcp`; chạy `doctor`, `credits`, generate 1 clip 9:16 8s, download.
- Đo: credit/clip, thời gian, tỉ lệ lỗi, có bị cảnh báo không.

**Giai đoạn 2 (3–5 ngày) — lớp điều phối:**
- Viết **local queue** (SQLite/JSON) + checkpoint + resume; budget ngày; credit cap; retry/backoff.
- **Project organizer**: rename theo `01_..., 02_...`, tạo collection theo chương; chạy qua CDP/DOM; không tốn credit.
- Batch 5 video "Xếp hàng - quiz" (việc đang chờ) + ảnh Nano Banana thử bố cục.
- Xuất sang TikTok Manager: manifest `{file, title, caption, hashtag, profile}`.

**Giai đoạn 3 (khi cần) — Cloudflare:**
- Worker + Durable Object giữ plan/state; Workflow cho pipeline; Code Mode cho tool call.
- Local runner poll qua Cloudflare Tunnel; kết quả về D1/R2; web/điện thoại theo dõi.
- Chỉ làm khi có nhiều máy/acc hoặc cần 24/7; đừng làm sớm.

### 4.3 Việc nên làm ngay (đề xuất)
1. **Chốt đường:** tiếp tục PakFlow hay chuyển acc riêng? (Mình khuyến nghị acc riêng + MCP.)
2. Nếu acc riêng: mình cài thử `gflow-cli`/`flow-mcp` trên profile Chrome riêng, chạy 1 clip, đo credit.
3. Nếu tiếp tục PakFlow: mình nâng script hiện tại thành queue + resume + budget; làm project organizer (rename/collection) bằng CDP/MSAA.
4. Chạy 5 video "Xếp hàng - quiz" đã chờ (bằng đường đã chốt).

---

## 5. Nguồn & mức độ tin cậy

### Đã kiểm (nguồn chính thức/đã chạy)
- Google blog: "New agents, mobile apps and Gemini Omni for Google Flow" (19/05/2026) — Flow Agent, batch edit, collection, rename.
- Google blog: "100 things we announced at I/O 2026" (20/05/2026) — Flow Agent, Omni, Flow Tools.
- Google Support: "Use the Google Flow Agent" — query free, daily limit; media tốn credit; edit/batch generate.
- Cloudflare blog: "Code Mode: the better way to use MCP" (26/09/2025) — code as plan, sandbox, isolates, API keys hidden.
- Cloudflare blog: "Code Mode: give agents an entire API in 1,000 tokens" (20/02/2026) — 2.500+ endpoint, 1,17M → ~1K token, 99,9%.
- Cloudflare docs: Code Mode, How it works, Durable runtime — search/describe/execute, approval, replay, rollback, snippets, 1M char limit.
- Cloudflare docs: Long-running agents — Durable Objects, schedules, fibers/stash, Workflows, sub-agents, plan as durability.
- Cloudflare docs: Workflows limits/pricing — 3.000 step/ngày free; 500k step/tháng + $0,80/100k; 1.024/10k–25k step.
- PakFlow website: home/pricing/about/privacy policy — gói 25k/45k credit, 20/30 ngày, 1 device, free trial, extension sync cookie, Pakistan-based, Aivrasol.
- PakFlow desktop app trên máy: `app.asar` có `flow-main.js`, `credit-tracker-main.js`, mask email/credit, chặn debug flags, vault, WebContentsView.
- Chạy thật: 6 clip 720×1280 8s qua PakFlow desktop/MSAA; tải 720p; credit 44.145 → 44.115 (30 credit cho 6 clip thử, có thể cập nhật chậm).
- MCP repos: `ffroliva/gflow-cli`, `GTAI-1/flow-mcp`, `ParkSangGwon/google-flow-mcp` — README, tool list, kiến trúc CDP/HTTP, credit cap, resume, batch.

### Chưa kiểm / nguồn phụ
- Con số **50 credit/ngày cho acc Google free** (README `GTAI-1/flow-mcp`) — chưa đối chiếu Google; có thể khác theo vùng/gói.
- **Giới hạn query/ngày của Flow Agent** theo từng gói — Google không công bố con số cụ thể trong bài support; chỉ nói Ultra nhiều hơn.
- **PakFlow server/proxy/credit** hoạt động nội bộ thế nào — chỉ suy ra từ app/privacy, không có tài liệu kỹ thuật.
- **MCP tool trên máy này** — chưa cài/chạy; chỉ đọc README.
- **Cloudflare deployment** — chưa dựng; mới đọc docs.
- **Giá Google AI** — tham khảo $4,99/$19,99/$99,99/$199,99 (one.google.com); có thể đổi.

### Giả thuyết cần thí nghiệm
- Dùng CDP trên **profile Chrome có PakFlow extension** để điều khiển Flow sâu: có thể hoạt động, nhưng có thể bị PakFlow/Google phát hiện (1 device, anti-scraping). **Không nên thử trên acc PakFlow đang dùng chính**; nếu thử, dùng acc phụ/rủi ro thấp.
- `gflow-cli`/`flow-mcp` với acc Google AI Pro của bạn: khả năng cao chạy được (họ đã có test thật), nhưng UI Google có thể đổi; cần chạy `doctor` và 1 clip thử.
- Code Mode giảm token trong bài toán này: ước tính mạnh, nhưng cần đo bằng số thật khi dựng queue.

---

## 6. Kết luận 1 dòng
**Flow Agent là bộ não của Google; ta không lấy được bộ não đó, nhưng ta lấy được đôi tay (CDP/MCP) và có thể xây bộ não riêng bằng Code Mode + queue bền — đủ để chạy việc lớn/dài, miễn là đừng xây trên acc PakFlow.**
