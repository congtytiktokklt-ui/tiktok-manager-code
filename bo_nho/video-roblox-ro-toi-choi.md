---
name: video-roblox-ro-toi-choi
description: "02/01/2027 người dùng nhờ nghiên cứu cách làm video truyện Roblox kiểu Rô Tới Chơi / \"In this town\"; số đo, cách dựng, đã gật làm 1 video mẫu, công cụ nằm ở data/video_roblox trên M1"
metadata:
  node_type: memory
  type: project
  originSessionId: 6ea61b3b-43b4-442e-8817-96a28946a806
  modified: 2027-01-02T06:50:36.022Z
---

02/01/2027 người dùng nhờ nghiên cứu kỹ kiểu video truyện Roblox của Rô Tới Chơi (TikTok @rotoichoi) và các kênh nước ngoài cùng kiểu. Cùng ngày họ bảo "làm 1 video mẫu đi, cần công cụ thì cứ cài": đã được gật làm 1 MẪU, chưa gật đăng hay làm loạt. Họ muốn cách làm ít tốn quota.

**Số đo 02/01/2027 (yt-dlp):** Rô: 124 bài từ 03/11/2026, tổng ~328,7 triệu xem, trung vị 2,3 triệu, dài trung vị 160 giây; nửa đầu 12 trung vị 2,5 triệu, từ 16/12 còn 1,25 triệu. 3 bài tải về: đổi cảnh 1,4–1,9 giây/lần. Kênh tiếng Anh: @larpniverse (1 bài 69 triệu, cuối 12 còn 50–150 nghìn), @jexario (từ 16/12 trung vị ~541 nghìn), @talesbyyoshi (2,85 triệu → 216 nghìn), @nr1chad (~7,5 nghìn).

**Cách dựng người khác công bố:** Roblox Studio có sẵn cổng MCP (create.roblox.com/docs/studio/mcp) cho Claude điều khiển; bộ hướng dẫn mở github.com/laSenu/roblox-in-this-town. Lúc xuất hình cửa sổ Studio phải hiện trên màn hình. Rô chưa nói rõ dùng công cụ gì.

**Công cụ đã dựng (M1, `data/video_roblox/cong_cu`):** giong.py (giọng Kokoro + giờ từng chữ) → nap.py (nạp nhân vật, phố, cảnh vào Studio) → soi.py (bảng ảnh kiểm) → xuat2.py (chạy qua man.ps1, 0,13 giây/khung, chạy tiếp được) → ghep.py (chữ, tiếng động, mp4). Người dùng ngồi máy khác: bấm nút Studio trên M1 bằng bam.ps1, đừng nhờ họ bấm. Studio tự trả máy quay về thẳng, phải giữ bằng RenderStepped (có sẵn trong canh.luau).

**Chưa kiểm:** luật chính thức của Roblox về kiếm tiền từ video, luật Creator Rewards (trang không mở được từ máy).

**Why:** kiểu này đang nguội dần ở tiếng Anh và nhiều người làm theo; các nguồn đều nói câu chuyện quyết định, không phải hình.
**How to apply:** nếu làm thì tự viết truyện, nhân vật và giọng riêng, không chép truyện hay nhân bản giọng Rô; thử ít bài rồi đo. Liên quan [[hoat-hinh-tu-lam-theo-video-no]], [[tap-trung-nick-beta]], [[kenh-nguon-cho-nguoi-my]].

**02/01/2027 chê mẫu đầu (tiếng Anh "bong_ve_nha"):** phải làm TIẾNG VIỆT; truyện, chuyển động và âm thanh chưa bằng Rô Tới Chơi, còn nhiều sạn. Đã làm bản 2 "Mất một ngày" (`data/video_roblox/mat_mot_ngay`).
**Why:** họ so thẳng với kênh lớn. **How to apply:** trước khi gửi phải đo so với Rô (`cong_cu/dong.py` độ động, `do_tieng.py` âm thanh), xem dải khung cả phim (`luoi.py`) rồi sửa sạn; quy trình: kich_ban.json → `giong_viet.py` doc/khop → `nap.py` → `xuat3.py … 10 thu` (bản thử 2 phút) → `xuat3.py` (bản thật, 20–25 phút) → `nhac.py` → `ghep2.py` → `kiem.py`.

**02/01/2027 hỏi cách nhanh hơn để "1 ngày làm được nhiều video cho nhiều nick".** Đã trả lời: kho cảnh + động tác dùng lại, quay thẳng thời gian thực (chưa thử), mỗi nick một loạt truyện riêng, không đăng cùng một video lên nhiều nick.
**How to apply:** tập 2 phải bấm giờ từng khâu (viết, dàn cảnh, chụp, ghép) để có số thật trước khi hứa số video mỗi ngày. Bản "Mất một ngày": chụp 20 phút máy cho 104 giây phim.

**02/01/2027 (chiều) chê tiếp bản "Mất một ngày":** giọng không hay, hình chưa chi tiết, màu chưa đẹp, tương tác chưa thú vị, tốn quota quá; muốn con khác / three.js nếu rẻ và đẹp hơn; bảo đọc kỹ skill trên mạng.
Đã đọc mã (chưa chạy): CocajolaOffical/town-story-engine (Blender, MIT, 33 nhân vật Roblox thật, kho cảnh + động tác, tự kiểm lỗi, AI chỉ viết plan.json), playlikemen/roblox-reels-skill (three.js + Remotion, nhìn kiểu truyện tranh viền đen, xa Rô), laSenu/roblox-in-this-town (Studio, 75 lỗi đã giải). Giọng người ta khuyên: ElevenLabs v3; Vbee cho giọng vùng miền.
**Why:** tự dựng từng cảnh bằng code ở Studio viết ~7 nghìn ký tự cho 10 giây phim, bộ Blender ~3,3 nghìn và ít vòng sửa hơn.
**How to apply:** đừng làm tiếp kiểu dựng tay ở Studio; đề xuất thử 20 giây bằng bộ Blender, chờ họ gật cài và chọn giọng.

**02/01/2027 (tối) cho phép "thử hết đi nhưng tìm giọng hay đã".** Đã cài Blender + town-story-engine ở `data/video_roblox/town`, giọng OmniVoice (chạy bằng CPU), đang chờ họ chọn giọng từ 6 mẫu.
- Giọng: lần trước nhạt vì dùng giọng đọc tin tức của vieneu. OmniVoice rõ lời nhất (whisper khớp 0,90–0,92; vieneu 0,8–0,87). Kéo cao độ bằng pyworld làm méo lời (0,64), đừng dùng lại. Bản ghép nhiều vai đạt 4,6 nửa cung, Rô 4,5–4,7.
- "Scutla" họ nghe nói là Sculta: chỉ nặn mô hình, không làm phim, không thay được Blender.
- Quy trình mới: loi.json + vai.json → `dien3.py` (giọng, chia 3 phần) → `dien2.py khop` (giờ từng chữ) → `dua_sang_town.py` → `make_video.py check` → `story_render.py --jobs 1` → nhạc `nhac_town.py`.
**How to apply:** card 4 GB chỉ dựng 1 cảnh/lần (`--jobs 1`); 4 cảnh cùng lúc đầy bộ nhớ, gần như đứng và có thể đụng nick. Đừng chạy giọng và dựng chồng quá nhiều, CPU từng chạm 99%.
- Phim thử Blender 15,8 giây "nói dối là lún đất" (`lun2/phim_thu_blender.mp4`): dựng 1080p + ráp mất 13 phút máy trên M1, tức bài 70 giây cỡ 1 tiếng (ước từ bản này). `--quality final` làm Blender sập trên card 4 GB, dùng `cong_cu/dung_town.sh` (mức preview, tự thử lại). Biển hiệu trong cảnh còn tiếng Anh. Chờ người dùng chọn giọng và chấm hình trước khi làm bài dài.
