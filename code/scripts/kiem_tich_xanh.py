"""Kiểm kênh YouTube đạt chưa giao (>= 100k sub) có TikTok tích xanh / chính chủ lớn dưới @ khác không (22–23/10/2026).

Người dùng 22/10: "kiểm tra các kênh trên 1 triệu ở TikTok, nếu có tích xanh phải bỏ đi"; 23/10: mở rộng xuống 100k sub,
và TikTok gần trùng tên >= 100k follower dù chưa tích xanh cũng bỏ (bước c quy trình: "có kênh tương tự thì không lấy").
Kênh lớn thường có TikTok chính chủ dưới @ khác (tim_link_yt chỉ thử @ cùng tên), nên mỗi kênh tra:
  1. Ô tìm kiếm người dùng của TikTok (Chromium không đăng nhập, bắt JSON /api/search/user/full) theo tên kênh,
     tên bỏ chữ Shorts/Official/TV... và @ kênh. Lần 22/10 bước này tìm ra 11/12 kênh bỏ.
  2. Kênh >= 1 triệu sub: thêm DuckDuckGo "<tên kênh> tiktok" → các @ TikTok nhắc tới, mở trang hồ sơ đọc user.verified.
  Thêm tên lấy từ link MXH trên trang YouTube (instagram/twitter/twitch/kênh YouTube chính): lần 1 chỉ tìm theo tên kênh
  thì sót, vd "Cody Shorts" là @codypremer, "ZHC Crafts" là @zhcyt.
Tích xanh = custom_verify / enterprise_verify_reason khác rỗng (trang tìm kiếm) hoặc user.verified (trang hồ sơ).
Tài khoản tích xanh có tên / @ / bio gần giống kênh → 'bo'. Tích xanh mà tên khác hẳn, hoặc chưa tích nhưng gần tên
>= 100k follower → 'xem' (so tên tự động nhận nhầm ~1/5: @BRIKLE ↔ @brinkley.cheo): người xem lại rồi ghi quyết định
vào QUYET_DINH. 'xem' chưa quyết định nằm trong link_BO "chờ xem lại", không lọt vào link_CHUA_DUNG.
curl_cffi không vào được trang tìm kiếm TikTok (22/10: trang chặn robot "Please wait...").
tim_link_yt.py chạy bước này ở cuối `chay` (kể cả --kiem-lai).

    python -X utf8 scripts/kiem_tich_xanh.py              # kiểm (chạy tiếp được), ghi data/tich_xanh_2210/ket_qua.jsonl
    python -X utf8 scripts/kiem_tich_xanh.py --tong-ket   # in bảng kết quả
    python -X utf8 scripts/kiem_tich_xanh.py --ap-dung    # ghi data/tim_link_2110/link_BO.json + xuất lại báo cáo tim_link_yt
"""
import argparse, json, os, re, sys, time, unicodedata, urllib.parse
from difflib import SequenceMatcher

if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding='utf-8')
S = os.path.dirname(os.path.abspath(__file__))
DA = os.path.dirname(S)
sys.path.insert(0, S)
import tim_link_yt as t

OUT = os.path.join(DA, 'data', 'tich_xanh_2210')
KQ = os.path.join(OUT, 'ket_qua.jsonl')
QUYET_DINH_JSON = os.path.join(OUT, 'quyet_dinh.json')
LINK_BO = t.LINK_BO
SUB_MIN = 100_000     # 22/10: 1 triệu; 23/10 người dùng chọn 100k
SUB_DDG = 1_000_000   # chỉ kênh từ mức này mới hỏi thêm DuckDuckGo (chậm, hay bị 202)
FL_CHU = 100_000      # TikTok gần tên chưa tích xanh từ mức này → 'xem' (bỏ nếu đúng chính chủ)
TU_PHU = r'\b(shorts?|official|offical|tv|channel|eng|english|fun|hub)\b'
# Xem lại bằng mắt mọi kênh có tài khoản tích xanh (22/10, lần chạy 2): {cid: (kết luận, @ tích xanh hoặc None, ghi chú)}.
# "Popular creator" cũng là tích xanh (trang hồ sơ @saifshawaf, @jezelle.x: user.verified = true).
QUYET_DINH = {
    # 14/12 noi that/van (Claude xem tay): 'Camper' tich xanh = hang giay Mallorca, khong lien quan
    'UCvDHapz4pL4Hx1gNJWUjZRA': ('giu', None, 'tich xanh tim ra la hang giay Camper, khong lien quan'),
    # 04/12 ngach hoat hinh giai thich (Claude xem tay)
    'UC4xDcLGTEslWvwBD7HAogqQ': ('bo', 'goodenoughanimation', 'Good Enough co TikTok rieng @goodenoughanimation 369k'),
    'UC714PX-D_8k8UuN2q7fVU1Q': ('giu', None, 'tich xanh tim ra la Peppa Pig, khong lien quan'),
    'UCHacVMLp7bHDC7e4eoPi9Dw': ('giu', None, '@psychologiesimple1 la kenh tieng Phap khac chu'),
    'UC_VeFWlNnRIg558hAeIpJ4w': ('bo', 'rickclips', 'Ricks Clips co TikTok rieng @rickclips 110k'),
    'UCKWaEZ-_VweaEx1j62do_vQ': ('bo', 'ibm', 'IBM Technology là kênh của hãng IBM'),
    'UCR1r4GPUBvdI0EJBpxKYPQQ': ('bo', 'pokemon', 'kênh chính thức Pokémon châu Á'),
    'UCKhx-TbkVeZpTTkG3YpAXBg': ('bo', 'sbmowing', 'cùng chủ: trang YouTube dẫn sang kênh SB Mowing'),
    'UC-tPIM8TedSF-CP5k6C2KBA': ('bo', 'spacestationgaming', 'cùng chủ Spacestation (video Adley); @spacestationanimation 189,8k chưa tích'),
    'UCzoKvjXr87KFhDw7sWLWelw': ('giu', None, 'LADB Restoration là người khác (kênh này là RestorationLWC, xe Jaguar/G Wagon)'),
    'UCEYlNI8wno2Xp7YUNdMN22A': ('giu', None, 'PANDA 🐼 là YouTuber tiếng Tây Ban Nha, kênh này là video hài tổng hợp (Thuỵ Điển)'),
    'UCSTHZbRXUV9A2pTpvOjOv0w': ('bo', 'mari_asmr.r', "chính chủ @mari_asmr.r (Mari Asmr, tiếng Bồ, 714k); Mariam's ASMR tích xanh là người khác"),   # 22/10 ghi 'giu' (luật cũ), sửa 23/10
    'UCNJZ9Jwam0Sw25Ard3kPurg': ('giu', None, 'University of Oxford không liên quan'),
    'UC6zbH1Z4G32bBV9wyK6ikPA': ('giu', None, 'Cô Giáo Quỳnh không liên quan'),
    'UCrX0YlkQ49cdB4iETgcYTig': ('giu', None, 'Paola Gallegos (@calligraphilic) là người khác'),
    'UCx-KHuSRKUX9hH1yLqWLMeg': ('giu', None, 'SR.MISHIWASI không liên quan'),
    'UCXN7NMwjjQpBHxzMwOPYzjQ': ('giu', None, 'eFootball không liên quan (PES là nghệ sĩ stop-motion)'),
    'UCeeHYKSxJPk0Hv2v-LLTdmg': ('giu', None, 'Oscar Meza là người khác'),
    'UCdNtqpHlU1pCaVy2wlzxHKQ': ('giu', None, 'ESA là cơ quan khác; @canadianspaceagency chỉ 195 follower, không tích'),
    'UC9ClItdGpAvS1JCyK1kVRAg': ('bo', 'dptruong', 'chính chủ: trang YouTube có paypal.me/dptruong; Arts Help tích xanh là người khác'),   # 22/10 ghi 'giu', sửa 23/10
    'UCAkK6PS2r3jQsTN5CeLho2g': ('bo', 'codypremer', 'chính chủ: trang YouTube dẫn sang @CodyPremer; các Cody tích xanh là người khác'),   # 22/10 ghi 'giu', sửa 23/10
    'UCg30tJ12oev-0CgSHT8JyWA': ('giu', None, '@roblox là hãng game, kênh là người chơi Thổ Nhĩ Kỳ'),
    # 23/10: 41 kênh 'chu_lon' lần 22/10 (gần tên >= 100k follower, chưa tích xanh), xem bằng mắt tên / bio / MXH.
    'UCgFXm4TI8htWmCyJ6cVPG_A': ('bo', 'toys_colors_official', 'cùng thương hiệu Toys and Colors ("Welcome to our new Account")'),
    'UCnwY6Zz-FjqJEeD1Vv6K0bw': ('bo', '_luke_did_that_off', 'tài khoản đăng nội dung LukeDidThat'),
    'UCNo5PGwGmfnEprEUUb9AGgw': ('bo', 'aaron.animaux', 'chưa chắc: Aaron, nội dung động vật (tiếng Pháp); kênh 8,6 triệu sub'),
    'UCMoeFiuxY3l45RFjso3E3vw': ('bo', 'the_blue_car', 'chính chủ: tên Kael Schoerlin, email kaelschoerlin@'),
    'UCSb_Sui6FBxVS4_ROsrU_Iw': ('bo', 'naturalhabitok', '"The official Natural Habitat Shorts TikTok"'),
    'UCiZ2z8F8ilr6SC7lOaxAQ4g': ('bo', 'camman.18', 'chính chủ: "10 mil on youtube", trang YouTube dẫn sang'),
    'UCWqputisUWigNFReyJurxaQ': ('bo', 'therealcarvs', 'cùng chủ Carvs (kênh này là bản tiếng Nga)'),
    'UCo_IB5145EVNcf8hw1Kku7w': ('bo', 'gametheoristofficial', 'chính chủ The Game Theorists'),
    'UCQiKHRVlA9_PQwdkaZ0hD-Q': ('giu', None, '@brinkley.cheo là người khác (kênh là hướng dẫn Lego)'),
    'UCw5VDXH8up3pKUppIvcstNQ': ('bo', 'slick.slime.sam.official', 'chính chủ Slick Slime Sam'),
    'UCDRx0wMgscsG6vPNB0sO65Q': ('bo', 'serbiangamesblyt', 'chưa chắc: cùng chủ SerbianGamesBL (kênh phụ đổi tên)'),
    'UC6ejXV1LENJP7Glx7RqF5Jw': ('bo', 'wyful', 'chính chủ Wyful (Shorts ghi @Wyful)'),
    'UCH2_Jj8m4Zbe26UMlGG_LVA': ('bo', 'kevtalbot', 'chính chủ (linktr.ee/kevintalbot)'),
    'UCFmL725KKPx2URVPvH3Gp8w': ('bo', 'asmrglowofficial', 'bio "ASMR YouTuber (ASMR Glow)"'),
    'UCUC_P0yFC89FtW66tIJW0Qw': ('bo', 'art.barada', 'chưa chắc: trùng tên BaRaDa (DuckDuckGo dẫn tới)'),
    'UCP93XSbEvfIyNcq6L3Z1QPQ': ('bo', 'woodworkingtoolstv.us', 'cùng tên Woodworking Tools TV, cùng nội dung'),
    'UChyVhy_NotUyPu5EY9Rg_XA': ('bo', 'badalovkanan', 'chính chủ Kanan Badalov (food blogger)'),
    'UC0GAUuYcMStrXqDepLjCcOA': ('bo', 'billo.gaming10', 'cùng tên Billo Gaming, cùng nội dung game'),
    'UCPbGiUt4Yu8EsaFM-KAmgjg': ('bo', 'sogrizzy', 'chính chủ: trang YouTube dẫn sang SoGrizzy'),
    'UCv3mh2P-q3UCtR9-2q8B-ZA': ('bo', 'ostrichplug', 'chính chủ Urban Rescue Ranch ("Sub to my YouTube")'),
    'UCqcOzx6P_BuF4oyvZsaPunw': ('bo', 'arikianime', '"The ONLY arikiAnime TikTok account"'),
    'UCwvOMGeTNZGLqTxWNtutotw': ('bo', 'mountainrugcleaning', 'chính chủ Mountain Rug Cleaning'),
    'UCP7eT6DcV6Dk5kWOc5hrC6A': ('bo', 'ryantricksmagic', 'chính chủ Ryan Tricks'),
    'UCDa4wAStLB_ose2d0w54X1Q': ('bo', 'rural_cuisine_', 'cùng tên Rural Cuisine, cùng nội dung'),
    'UCAYmlecATSG0wc5IxsFJSbQ': ('bo', 'dougiesharpe', 'chính chủ ("Fact Guy", Canada)'),
    'UC-biucJWhM8HwjsQ96uoIUw': ('giu', None, 'Cartoons Club / Cartoon Drawing khác tên kênh'),
    'UCcsRn02AIvbN0TMb2s7wDmg': ('giu', None, '@beamng_infinium là người khác'),
    'UCtM58H2QaTXTi7OIRAVgAGg': ('bo', 'spizee.goat', 'chính chủ Spizee'),
    'UCsa7w3Kjl8CAbHPVoVQ903Q': ('giu', None, '@techbrofx (hiệu ứng AR) / @techbro.bd (cửa hàng) là người khác'),
    'UCXjvsikVclbNRGRlzr8jTEg': ('bo', 'bbldoesntexist', 'cùng tên Baseball Doesnt Exist, cùng nội dung'),
    'UC1v5FJSZw5oSqxeSId2eraw': ('giu', None, '@karissaeats / @kissaeats là người khác'),
    'UCplI2c7o1NZHcpZAq2cxuyQ': ('giu', None, 'CutiePetsCorner / Petcorner (Thái) là người khác'),
    'UCk-VjT9epcCoRsE1nnQCUiQ': ('giu', None, '@foodforshot2 (bán tài khoản) / @foodforshot88 (review đồ ăn) là người khác'),
    'UCGI3LgzJrX0V8vMbsnKm8CA': ('giu', None, '@funfacts262 là người khác'),
    'UC5_QJxDeFiHo5u9PXERSI_Q': ('bo', 'ninjaroblox69', 'cùng tên @NinjaRoblox, cùng nội dung Roblox'),
    'UC0cx38VIfmVZva-rYnMmevQ': ('bo', 'amandinharofc', 'chính chủ ("Youtuber +11M de inscritos")'),
    'UCScDF2J7q-XJi6MhykvyK9Q': ('giu', None, '@arjun_artist là ca sĩ khác'),
    'UC5R0wgIYygsLVRwaKtSSGVA': ('bo', 'innovacraftsofficial', '"Official Youtube channel Innova Crafts"'),
    'UCMpuf80FwKLHrELwDXqZH4w': ('bo', 'hi.u_official', 'chính chủ HIU 하이유'),
    'UCCPTeTkIJcFslIQEk4qjl0w': ('bo', 'generic_woodworking_yt', 'bio "Generic woodworking on YouTube"'),
    'UCCGWAomYBjF297s9BcjNpHg': ('bo', 'cat.memes.hub', 'cùng tên Cat Memes Hub, cùng nội dung'),
    'UCo8bcnLyZH8tBIH9V1mLgqQ': ('bo', 'theoddtiktoksout', 'TikTok chính chủ TheOdd1sOut ("tiktoks that I make") (xem tay 24/10)'),   # @theodd1sout
    'UCs-S2wp4ID5G-L8lEVa8OWQ': ('bo', 'eidansanker.il', 'trang Israel của @master.sanker = chính chủ Eidan Sanker (xem tay 24/10)'),   # @EidanSanker
    'UCWFKCr40YwOZQx8FHU_ZqqQ': ('bo', 'zacksjerryrig', 'chính chủ Zack JerryRigEverything (xem tay 24/10)'),   # @JerryRigEverything
    'UCL6JmiMXKoXS6bpP1D3bk8g': ('bo', None, 'hãng Donut Media (kênh của hãng, như IBM); acc tìm thấy là người khác (xem tay 24/10)'),   # @Donut
    'UCR9Gcq0CMm6YgTzsDxAxjOQ': ('bo', 'griantiktokofficial', '"The official Grian tiktok account" (xem tay 24/10)'),   # @Grian
    'UCXdNzYZQxIb40-wH0lv65Tg': ('bo', 'vitmi100', 'cùng tên VITMI, 106,9k (xem tay 24/10)'),   # @Vitmii
    'UCfA5CSlYGseqSeOhsiiZTfw': ('bo', 'sturniolo.triplets', 'chính chủ Sturniolo Triplets 9M (xem tay 24/10)'),   # @SturnioloTriplets
    'UCA1eKcNc14rzY2yv6nWfEUw': ('giu', None, '@ryth_is_hot là người khác (xem tay 24/10)'),   # @Ryth
    'UCDGIfipZJ9dZKzt4wRgzwLQ': ('bo', 'ajmodelmaker1', 'chính chủ AJ Model Maker (kênh Ấn Độ) (xem tay 24/10)'),   # @Aakash946
    'UC2YEFur8hvU8XDkw74yVOxA': ('bo', 'guma_cook', 'chính chủ Guma Cook 2,1M (xem tay 24/10)'),   # @Gumacook
    'UCGu9-9FqQtXAitxkOnHzz6Q': ('bo', 'kingkashif9999', '"King Games" cùng nội dung BeamNG/GTA (xem tay 24/10)'),   # @King-Games
    'UCgV3ODiWCzMvovfLXCU7kNQ': ('bo', 'cashbaker', 'Cash Baker tích xanh = chính chủ Cash & Maverick (xem tay 24/10)'),   # @Cashandmaverickbaker
    'UCytgnJE6TrzTTq19GYCOyTg': ('bo', '_tylerblanchard_', 'chính chủ Tyler Blanchard (xem tay 24/10)'),   # @TylerBlanchard
    'UC9K44RtwiROAwCpALm1wdyQ': ('giu', None, 'Ninh Dương Lan Ngọc / NDL Ringside là người khác (xem tay 24/10)'),   # @NDL
    'UCfWozMZjapPKZBQ_PnwDocg': ('bo', 'koreannosh', 'chính chủ Koreanosh 2,2M (xem tay 24/10)'),   # @Koreanosh
    'UCPLMPHT-d8GZOqL_AHJFdQQ': ('bo', 'parrotx2', 'chính chủ Parrot ("GO TO MY YOUTUBE") (xem tay 24/10)'),   # @ParrotX2
    'UCtxbV-l2t708Y4tkGSn2IZg': ('bo', 'bundunlive', 'chính chủ Bundun (xem tay 24/10)'),   # @Bundun
    'UCLVihavmaUONy0SeOX_F7aw': ('bo', 'itssarahgracee', 'chính chủ SarahGrace ("a youtuber") (xem tay 24/10)'),   # @TheSarahGrace
    'UCkyRXzzqd2DQVRu4xnc0GnA': ('bo', 'kaye_yt', 'chính chủ KAYE (Roblox) (xem tay 24/10)'),   # @KAYE
    'UC6889KWo5GDEqcYaym1lq9g': ('giu', None, 'Master Builder Alec là kênh khác (#27) (xem tay 24/10)'),   # @MasterBuilders
    'UCoYsNzzRP22LD2SR_J539KQ': ('bo', 'klfoltyn', 'chính chủ KFoltyn (xem tay 24/10)'),   # @foltynOfficial
    'UC3yHtryql8S7y2jukpFsZSg': ('giu', None, 'các acc Tomato là người khác (xem tay 24/10)'),   # @TomatoFortnite
    'UCdcTLCGVHahVn779WTO78tw': ('bo', 'mayawinks', 'chính chủ Maya Winky 4,5M (xem tay 24/10)'),   # @MayaWinkyASMR
    'UCIGEtjevANE0Nqain3EqNSg': ('bo', 'tysytube', 'chính chủ TysyTube ("Check My Youtube Channel") (xem tay 24/10)'),   # @TysyTube
    'UCYFo16eFDNhD3W_POj9gKFw': ('bo', 'talkinkittycat', 'chính chủ Talking Kitty Cat (Steve) (xem tay 24/10)'),   # @stevecash83
    'UC6SVhzvYz19q-_PiVEcCgvw': ('bo', 'toys_colors_official', 'acc chính thức Toys And Colors (xem tay 24/10)'),   # @ToysandColours
    'UCiZKQvmrtQzecByWmMg7fnw': ('bo', 'masterbuilder_alec', 'chính chủ Master Builder Alec 2,4M (xem tay 24/10)'),   # @masterbuilderalec
    'UCJEdqOhpTEtHf246ri8vkrw': ('bo', 'lich_crew', '"Official Lichtenstein TikTok" (xem tay 24/10)'),   # @Lich
    'UChStfPQJoxmZIqJcSzaF9Jw': ('giu', None, 'các acc Daily Quiz là người khác (Tây Ban Nha/Bồ Đào Nha) (xem tay 24/10)'),   # @DailyQuizYT
    'UCJpm8bKo-VBKHDctbAhLe5g': ('bo', 'babybus.kid', 'hãng BabyBus có TikTok chính thức (xem tay 24/10)'),   # @babybus-carsworld
    'UCT80YajolSXW8_ST9TFYS3Q': ('giu', None, 'Yoniii / DJLovesTurbo là người khác (xem tay 24/10)'),   # @djcook
    'UCcAbV5NEHxbhdVKHirkoObA': ('giu', None, 'Fortnite Official không phải chủ kênh (xem tay 24/10)'),   # @NewScapeProFortnite
    'UCQTQ6k4yQnWb2ZS__62vMhw': ('bo', 'the.hamilton.collection', 'chính chủ Hamilton Collection 1,5M (xem tay 24/10)'),   # @TheHamiltonCollection
    'UCmcUAA6iuCZHQMWXtoYHZBg': ('giu', None, '@minicooking88 tên khác (Mini Cooking), không bio (xem tay 24/10)'),   # @TinaMiniCooking
    'UCpFC1R_aZOH3AfCuEMZrJUQ': ('bo', 'benazelart', 'kênh tổng hợp video Ben Azelart, Ben Azelart có TikTok tích xanh 16M (xem tay 24/10)'),   # @BenAzelartTopVids
    'UCnUdaxbBMPQ9o9KVz7Oa6eQ': ('bo', 'apolloandfrens', 'chính chủ Apollo and Frens 3,1M (xem tay 24/10)'),   # @ApolloandFrens
    'UCYdlyr1P-xGpOZ98Rk6u70w': ('bo', 'jared_and_milo', 'chính chủ Jared and Milo (xem tay 24/10)'),   # @jaredandmilo
    'UCVFqk8JxVGg2_99AmqFdS4g': ('bo', 'dmotta3', 'chính chủ Danny Motta 3M (xem tay 24/10)'),   # @DannyMotta
    'UCH11eQQ-QyfppeMsQJU6fMg': ('bo', 'kenzie.fashion', 'chính chủ Kenzie Yolles (xem tay 24/10)'),   # @kenzieyolles
    'UCfpM3IBAXN-ifQp-uxb5giQ': ('bo', 'blacktailstudio', 'chính chủ Blacktail Studio (xem tay 24/10)'),   # @blacktailstudiouncut
    'UCElqQlsab8XmZsKypLYSzEQ': ('bo', 'fiqueayubclips', '"Official Clips" của Fique (xem tay 24/10)'),   # @fiqueayub
    'UCymJsGYIOXj3bwo3yHGI5Ig': ('giu', None, '@foodlover0024 tên khác, không rõ cùng chủ (xem tay 24/10)'),   # @MyNaturalFood
    'UCXhpREtO1RJLixvTnyuDomA': ('bo', 'titan13toyus', 'chính chủ Titan13Toy (xem tay 24/10)'),   # @Titan13Toy
    'UCOhzOImpPwT1klYmttywq3w': ('giu', None, 'các acc Dylan là người khác (xem tay 24/10)'),   # @Dylan
    'UCYLHs-NR2le96KKqXofUOXg': ('bo', 'toastygoobers', 'tên "Gab Smolders" = chính chủ (xem tay 24/10)'),   # @GabSmolders
    'UCFeQdlWLyeZoBHbRxoo2a5A': ('bo', 'sierra2r', 'chính chủ Sierra Rose 4,2M (xem tay 24/10)'),   # @sierraarrose
    'UCs8xP5Q0E1T6YdNH7qxaZbg': ('bo', 'itsariannetorres', 'chính chủ Arianne 3,1M (xem tay 24/10)'),   # @Itsariannetorres
    'UC_74cZqwx2-NppYqrq824UQ': ('giu', None, 'Watsons / 911onABC là người khác (xem tay 24/10)'),   # @911Reviews
    'UCN_q4RSGPxo7IsFtLSRkSQQ': ('bo', 'randa.rosa', 'chính chủ Randa Rosa 2,9M (xem tay 24/10)'),   # @Randa_Rosa
    'UCCJKYmA9FNT0YmEW9qsBTvg': ('bo', 'galaxyrestore168', 'chính chủ Galaxy Restore 1,6M (xem tay 24/10)'),   # @GalaxyRestore
    'UCULpiAa8nIl_e68y59VYjHQ': ('giu', None, 'các họa sĩ tích xanh là người khác (xem tay 24/10)'),   # @thevirtualinstructor
    'UCRX9k5yKeHwjZ0CS-NMEXgQ': ('giu', None, '@lego (hãng) không phải chủ kênh Lego Food (xem tay 24/10)'),   # @legofood
    'UCti1yCgI9DP1rOm64v5M-iQ': ('bo', 'squeezeluck', 'acc chính thức SqueezeLuck (xem tay 24/10)'),   # @SqueezeLuck
    'UCsuYEYtsPwJEhJpUt1dTVWA': ('bo', 'anonasmr_yt', '"Cuenta oficial del canal Anon ASMR" (xem tay 24/10)'),   # @anoASMR
    'UCUSfEor0VihlL4fMt-VlLgQ': ('bo', 'lennonthebunnyofficial', 'chính chủ Lennon The Bunny (xem tay 24/10)'),   # @LennonTheBunny
    'UCU3ybPY40WciA-FypsbNUtA': ('giu', None, 'Albirroja / FotbalMania là người khác (xem tay 24/10)'),   # @FootballManiashort
    'UC6Y5nKjKcvecVc44e8Vv2Kw': ('giu', None, '@cat_franklin là người khác (xem tay 24/10)'),   # @CatRankingLine
    'UC3EV6Rrp_WOlrXe8xMgOWDg': ('bo', 'puy_roti_lady', 'chính chủ Puy Roti Lady (xem tay 24/10)'),   # @puyrotilady
    'UCBMY7PV0iY31BZvMCuD1ZNw': ('giu', None, 'Funny Or Die / FunnyBros là người khác (xem tay 24/10)'),   # @funnyshorts-r2m
    'UCBn-GhFkX5xkfYNIGO3Fdjg': ('bo', 'yuhanlifeatbelize', 'bio "Youtube: SlingshotBwai" (xem tay 24/10)'),   # @SlingshotBwaii
    'UCjDMb-KPxfVv3EeO1jDoJvw': ('giu', None, '@seejackson là fan account, Ghost Wrecker là người khác (xem tay 24/10)'),   # @GHOSTJERKER
    'UCLQZyEJ4K5CH5cid7ZKNOSw': ('giu', None, 'Tom and Jerry không phải chủ kênh (xem tay 24/10)'),   # @TTTMonsterTrucks
    'UCHzsWIzpyOteF4vtMB169xw': ('giu', None, 'FIFA Women không phải chủ kênh (xem tay 24/10)'),   # @Football.sui7
    'UCV9I2Yb0T63JdQ6AaryfGTA': ('giu', None, 'Spritzer Water là hãng nước, khác (xem tay 24/10)'),   # @Spritz_Shorts
    'UCbBNu7qt9Je5eeyocPUYuQw': ('bo', 'freaky3_d', 'chính chủ Freaky3D (xem tay 24/10)'),   # @Freaky3D
    'UCL-Tm21Rft-u6EI18n0EN2w': ('giu', None, 'các acc rusty là người khác (xem tay 24/10)'),   # @Rusty._
    'UC1u7Yw96GX8KMIjaGDLAQrQ': ('bo', 'theemessybaker', 'chính chủ Messy Baker (xem tay 24/10)'),   # @MessyBaker
    'UClbyDE35Q8d_OE9wyonGOGA': ('bo', 'galaxyrestore168', 'chính chủ Galaxy Restore 1,6M (xem tay 24/10)'),   # @galaxyrestoreshorts
    'UC-WRBAagtTDrhRzDaDdNduQ': ('giu', None, '@rachelove_ không rõ cùng chủ (xem tay 24/10)'),   # @RachhLovesLife
    'UCcbuDomEl0XhnsdMMIR_sBg': ('giu', None, 'Jhonny Ranks là ca sĩ khác (xem tay 24/10)'),   # @HoneyRanks
    'UCZyP86SnQD9CuV-y0z-NPNQ': ('giu', None, 'acc funny animals chung chung, không phải chủ kênh (xem tay 24/10)'),   # @funnyanimalstvofficialyt
    'UCPqxruy51FMQ50sDJdOjXhQ': ('bo', 'mojahed.fudailat', 'chính chủ Mojahed Fudailat (xem tay 24/10)'),   # @MojahedFudailat
    'UCnAVAs19ZV2aKYnsESN24WA': ('bo', 'gixxer_brah', 'chính chủ Gixxer brah ("I make YouTube videos") (xem tay 24/10)'),   # @gixxerbrahshorts
    'UCZERHN_pwuoek49JFDIxz4A': ('bo', 'prestonsasmr', "chính chủ Preston's ASMR (xem tay 24/10)"),   # @Prestonsasmr
    'UCamuUo6F8lnuWM5HTgY19eg': ('giu', None, 'Poppy Playtime là game khác (xem tay 24/10)'),   # @ToysPlayTime
    'UCEM2R1eq1SG4UQZHX3LZr4g': ('giu', None, 'acc facts chung chung (xem tay 24/10)'),   # @Fun-Facts-55
    'UC05zdKbFOqfv_bzMTv41GOw': ('giu', None, 'acc Animal Rescue chung chung (trang đăng lại) (xem tay 24/10)'),   # @AnimalRescue
    'UC556b-Cl0Fp02iMc96yoJbg': ('giu', None, 'Franklin.WWT / Franklin Pickleball là người khác (xem tay 24/10)'),   # @BBQwithFranklin
    'UCqLbTAc5Mn2cJDu1-FZ2W3g': ('bo', 'tiago_catarino_', 'chính chủ Tiago Catarino (xem tay 24/10)'),   # @TiagoCatarino
    'UCbprhISv-0ReKPPyhf7-Dtw': ('giu', None, 'Science to the Max! là kênh khác (xem tay 24/10)'),   # @ScienceMax
    'UCap9Rz7KHJ6PCUGxe1PAcWw': ('bo', 'theasmr.fairy', 'chính chủ ASMR Fairy 2,8M (xem tay 24/10)'),   # @TheASMR.Fairyy
    'UCVQ2vcEZN9mmM9N8XJsyyPA': ('giu', None, 'Ja Morant là người khác (xem tay 24/10)'),   # @JoBroMemes
    'UCHsrL1KyB9GJEc4u_BqmXNQ': ('bo', 'tina.fidgettoy.factory', 'chính chủ Tina fidgettoy factory (xem tay 24/10)'),   # @Tina_fidgettoy_factory
    'UC2prblxnRqxGvdKWfERvjjw': ('giu', None, '@blue là người khác (xem tay 24/10)'),   # @FamousPoepleRanking
    'UCNMmEtHV7-KmajNWpS2nnDg': ('bo', 'carter_folian', 'chính chủ Carter Folian 3,7M (xem tay 24/10)'),   # @carter.folian
    'UCGL9tXYfou32iIq51JZH_Rw': ('giu', None, 'Paper Planes là ban nhạc Thái (xem tay 24/10)'),   # @paperplaneschannel1111
    'UCL-kXxSnnadCdBVdlQqSWTw': ('giu', None, 'acc funny cat chung chung (xem tay 24/10)'),   # @RankingCatz
    'UCVjPEtmuxWxS5Lv6vloFVPg': ('giu', None, 'Memezar là trang khác (xem tay 24/10)'),   # @tierlistmemez
    'UCv7xQzLmKUWPUgWnW5JHI7w': ('giu', None, 'Netflix Family không phải chủ kênh (xem tay 24/10)'),   # @oldmacdonaldhadafarm
    'UCkFzMAETFlYDeKM169VLr1w': ('bo', 'cup.of.morning.swag', 'chính chủ Hallie Parrott (xem tay 24/10)'),   # @HallieParrott
    'UCxIu58e9tuENg3EWgQFTfnw': ('giu', None, 'Wood Design Lebanon là người khác (xem tay 24/10)'),   # @WOODDESIGN6730
    'UC3SDDMCiMGdci_9F3cMfAcg': ('bo', 'jameskibs__', 'chính chủ James Kibs (xem tay 24/10)'),   # @jameskibs
    'UCDHcwfBGAQIuLHzNncoHXjg': ('giu', None, 'Fobia là kênh bóng đá Ả Rập, khác (xem tay 24/10)'),   # @FubiaCraft
    'UChNWxrTlmh4IRSevon1X93g': ('giu', None, 'Dr Joe Dispenza là người khác (xem tay 24/10)'),   # @TheQuantifiedScientist
    'UCF-XNX7SyGzYVsq0NWaVbQg': ('bo', 'asmrjade_yt', 'bio có địa chỉ ASMR JADE = chính chủ (xem tay 24/10)'),   # @ASMRJADE
    'UCRRe2aIvv4HlEM-M3X5rl5g': ('giu', None, 'DramaBox không phải chủ kênh (xem tay 24/10)'),   # @trendingrankingshorts
    'UCQVDvwdZ3fJW7v2MsvNmADQ': ('giu', None, 'Nik Pranks là người khác (xem tay 24/10)'),   # @NicoleRanks
    'UCNQun4-0eec9H__s4-vNHwA': ('giu', None, 'Roblox (hãng game) không phải chủ kênh (xem tay 24/10)'),   # @RoseRobloxShorts
    'UC8zmSn2uRCkq34MeDvPXDJg': ('giu', None, 'ReelShort / các acc rae là người khác (xem tay 24/10)'),   # @rae-shorts
    'UCsQxkxmCZrciRAX8VwD1bBA': ('bo', 'whitneyhollandd', 'chính chủ Whitney Holland (xem tay 24/10)'),   # @WhitneyHolland-w5e
    'UC2sLtDxcntvFq2ARAVoprLg': ('giu', None, 'acc Geography chung chung (xem tay 24/10)'),   # @Geographyify
    'UCVRX-xxa69loL7-Ac2vAF_w': ('bo', '_primevsprime_', '"YouTube Reviewer, Check out my YT channel" (xem tay 24/10)'),   # @PrimeVsPrime
    'UCWnKjnLTpex9YnJEChuVuqw': ('giu', None, 'Funny prank là trang khác (xem tay 24/10)'),   # @FunnyFurRank
    'UCxrQVvAk6AZpw1xsj9s4Urg': ('giu', None, 'Slime time là acc Nga, khác (xem tay 24/10)'),   # @SlimeTyme
    'UCE0PiuKj_QDMwqNeRimoXbQ': ('bo', 'everythingethan', 'chính chủ EthanOnEverything (xem tay 24/10)'),   # @EthanOnEverything
    'UCMEz0IwLEypGgtGcFcSKhzg': ('bo', 'stephnie.queen', 'cùng tên Stephnie Queen 367k (xem tay 24/10)'),   # @StephnieQueen
    'UCG9MJg1tsIxzVCcvtizIcxw': ('giu', None, 'acc Horses chung chung (xem tay 24/10)'),   # @horses.official
    'UCrpp6Riy9JEMx-w7MsaPrFA': ('giu', None, 'các acc pangi là người khác (xem tay 24/10)'),   # @Pangi
    'UC-rITWudvyiB2Q1O0FHnp2g': ('bo', 'omarthecritic', 'chính chủ OmarTheCritic 1,1M (xem tay 24/10)'),   # @OmarTheCritic
    'UCXS_bhIJrCQl5EhDxhZiwlg': ('bo', 'prankshort', 'cùng tên prankshort 275k, cùng nội dung (xem tay 24/10)'),   # @prankshortsss
    'UCB9SyjqJRibhcJ0S3wZ0dhg': ('bo', 'beamng.rebels', 'chính chủ BeamNg Rebels (xem tay 24/10)'),   # @BeamNgRebels
    'UClbvHxGrjMU3M39PwzRXuKw': ('giu', None, 'các acc Braden là người khác (xem tay 24/10)'),   # @BradenShorts
    'UCxEw7z2K5I_-gn207k_AanQ': ('bo', 'patrick42069lmao', "chính chủ Patrick's ASMR (xem tay 24/10)"),   # @PatricksASMR
    'UCFcpPAxFlK4D-JTNJGPqLog': ('bo', 'lorelmni8mp', 'cùng tên Pets.funny.cat (xem tay 24/10)'),   # @Pets.funnycat_20244
    'UCE9UqO3J3G7_WqGJLWNzvjg': ('giu', None, 'Crazy Frog là nhân vật khác (xem tay 24/10)'),   # @frogarchist
    'UCzsNOdt1JYYycOfJ70QMmew': ('giu', None, 'TopCarsSV là người khác (xem tay 24/10)'),   # @TopCarsTV
    'UC-NYYqHrvB6sopa5HhMuKGg': ('giu', None, 'HIDIVE là hãng khác (xem tay 24/10)'),   # @DireHit
    'UCV0U3ZfGPLRZL_qdz_FPhUA': ('bo', 'jshock9nine', 'chính chủ Jshock 2,7M (xem tay 24/10)'),   # @Jshock9nine
    'UC4T-dq1S54ffX-Flh88aOpw': ('giu', None, '@lego (hãng) không phải chủ kênh (xem tay 24/10)'),   # @UltimateLego
    'UCv7Bo8q09HNHFMTkEaCiwjg': ('bo', 'abcdrawing2', 'cùng tên ABC Drawing 659k (xem tay 24/10)'),   # @ABC_drawing
    'UC1FIRpwZhE0oubN6fWaEVsg': ('bo', 'samuelszuchan', "chính chủ Sam Szuchan (Sam's POV) (xem tay 24/10)"),   # @sszuchan
    'UC8Wre8KXWFQQzt0dx7_qCdA': ('bo', 'neeldesai_', 'chính chủ Neel Desai ("Full Videos on YouTube") (xem tay 24/10)'),   # @NeelDesai
    'UCMXppl1Eud-rtMJkQDuaCTw': ('bo', 'pxhobbies', 'chính chủ Px Hobbies (xem tay 24/10)'),   # @PxHobbies
    'UC8V3SLsj1hNF9SHhyiEMmcQ': ('bo', 'naomicartoons', 'chính chủ Naomi 3,2M (xem tay 24/10)'),   # @Naomicartoons
    'UCqAKnz2sHsJPOrCyOvdf-iA': ('giu', None, '@freydot không rõ cùng chủ (xem tay 24/10)'),   # @FreyzPlayz
    'UC6xEgMGJQW6CVEIVg3Y7JTQ': ('giu', None, 'acc Funny Memes chung chung (xem tay 24/10)'),   # @Funnymemes4508-y5h
    'UC5IwgAl5EvEq_vNVnXo4VKA': ('bo', 'horsehumane', 'chính chủ Horse Plus Humane Society (xem tay 24/10)'),   # @hphs
    'UCaMI0cj6aqMlK_d7bODYSXg': ('giu', None, 'acc funny animals chung chung (xem tay 24/10)'),   # @BossFunnyAnimals
    'UC0iZ4nTFcypal7b8CXZqlEA': ('giu', None, 'các acc Tsuki là người khác (xem tay 24/10)'),   # @TsukiCove
    'UCFVDrSE6wQekKX5H3DEaGiQ': ('giu', None, 'Street_Food là trang khác (xem tay 24/10)'),   # @StreetFoodCam
    'UC--RCq0wP1Ra5cBX8QT209Q': ('giu', None, 'acc funny animals chung chung (xem tay 24/10)'),   # @BigFunnyAnimalsCartoon
    'UC0QpAu2GqDaor4I9_pl7I7w': ('giu', None, 'Stokes Twins / Michael Jackson là người khác (xem tay 24/10)'),   # @TheTakedownTwins
    'UCd-o3-ZJvazLOiqP-lk7p4Q': ('giu', None, 'acc funny chung chung (xem tay 24/10)'),   # @Funny-PetsVideo
    'UCDgctv8mlh5FiWg2a78e00w': ('bo', 'muskokapuppyyoga0', 'chính chủ Muskoka Puppy Yoga (xem tay 24/10)'),   # @MuskokaPuppyYoga
    'UC_gOzYf7eLJ-VWElCuAVOmg': ('giu', None, 'Pixar / Monster Jam không phải chủ kênh (xem tay 24/10)'),   # @MeteortheMonsterTrck
    'UCGUbk16WF2fyx-3gBEWrBZw': ('bo', 'macdannyyy', 'chính chủ Macc Danny 1,4M (xem tay 24/10)'),   # @DannyAnene
    'UCCGTu-xR9_pGXe-v2vMBoMQ': ('giu', None, 'acc Top Animals chung chung (xem tay 24/10)'),   # @Top_Animalss
    'UCrVdyuZi8BD6lH8ZVsqYh7Q': ('bo', 'rankitdailyhq', 'cùng tên RankItDaily (xem tay 24/10)'),   # @RankitDaily16
    'UCRgG5jJFTlRup13nVR9akcA': ('giu', None, 'Sergio Galliani / Sergi là người khác (xem tay 24/10)'),   # @CarWarsYT
    'UC57icuTEVSjosTEd6FIXvsQ': ('giu', None, 'Spark_Shorts là trang khác (xem tay 24/10)'),   # @SpaceflightsShorts
    'UCzuie21ADz_tGifBxkNXS9w': ('giu', None, 'ANTV là đài khác (xem tay 24/10)'),   # @AntsBBQStory
    'UCASn6-lPjhKqgCFgf4BJj-g': ('bo', 'pokemon', 'kênh chính thức Pokémon Malaysia (xem tay 24/10)'),   # None
    'UCV0v8M_yhYQKZTtstuj9yzQ': ('giu', None, 'League of Legends / Fear Factor không phải chủ kênh (xem tay 24/10)'),   # @FearLOLRanking
    'UCfePuvbHhkss9DIzC80mTvg': ('giu', None, 'kênh fan Roblox; @flamingobloxx không rõ cùng chủ (xem tay 24/10)'),   # @FlamingoRoblox259
    'UC3hUqJQHfKVfwxSb2Qg_JDg': ('bo', 't0pzy', 'chính chủ Topzy 1,8M (xem tay 24/10)'),   # @topzy2
    'UCS1TfAapbr2J8izI8MH3ttw': ('giu', None, 'Cash App không phải chủ kênh (xem tay 24/10)'),   # @financialtechlab
    'UCr_uz-iWzyR1VJNlN-E1y7w': ('giu', None, '@3d_pranting2 là trang khác (xem tay 24/10)'),   # @3DPrintedTabletop
    'UCoPCRJOvz7W5paGjQL9Oxnw': ('giu', None, '@trending0153 là trang khác (xem tay 24/10)'),   # @GTATrending
    'UC79SPu4W5b17kwKBNDB-BPw': ('giu', None, 'Fact Films 3D là trang khác (xem tay 24/10)'),   # @FunFactFilms
    'UC_EqWmH6Ger3zSHvpN1-Khw': ('giu', None, 'PK Street Food là kênh khác (xem tay 24/10)'),   # @pustreetfood
    'UCc_51TT82MXv6oR3G7eOlsQ': ('bo', 'defineranked', 'chính chủ Define Ranked (xem tay 24/10)'),   # @DefineRanked
    'UCwu1EuS667yLF2l_IdO4qSg': ('giu', None, 'Imu Arts là người khác (xem tay 24/10)'),   # @EasyDrawingJW
    'UCWR8r6o8MzPVjbOHOAxJrkw': ('bo', 'imthatgeoguy10', 'chính chủ ImThatGeographyGuy (xem tay 24/10)'),   # @GeoEditz1010
    'UCczB7JN1T_6ExX0GUpIfBrQ': ('giu', None, 'Cô Giáo Quỳnh là người khác (xem tay 24/10)'),   # @NortheastAnimalRescue
    'UCsEKihS0O8noS7-50fk_0cw': ('giu', None, 'các acc Antonio là người khác (xem tay 24/10)'),   # @Vofiic
    'UCcuja1O0vlAubNxtO_C1pvw': ('giu', None, 'Block Blast là game khác (xem tay 24/10)'),   # @BrickBlasts
    'UCMQL-d-Qkza_ltikkBXbQHQ': ('bo', 'emilyblacktok', 'chính chủ Emily Black 1,7M (xem tay 24/10)'),   # @EmilyBlackASMR
    'UCxsADXjvSnlwtiHe9Ws-ZPg': ('giu', None, 'BRICKS magazine là trang khác (xem tay 24/10)'),   # @Bricksnkits
    'UCY62oxtmOKk5-JLJOXBMWnA': ('bo', 'jimenibby', 'chính chủ Gibby 3,9M (xem tay 24/10)'),   # @gibby
    'UCJ0-OtVpF0wOKEqT2Z1HEtA': ('bo', 'electroboomguy', '"The REAL Mehdi of ElectroBOOM" (xem tay 24/10)'),   # @ElectroBOOM
    'UCe7SFOrT6D_ubcwkQMUG7eA': ('bo', 'anadrimi', 'email annadreamyasmr = chính chủ (xem tay 24/10)'),   # @annadreamyASMR
    'UCgpsq1tKqgZP8bhoSjV38zQ': ('bo', 'kokunsito', 'chính chủ Kokun (xem tay 24/10)'),   # @ElKokunMC
    'UCHQnFdxn3kqIzx4yLENS-Iw': ('bo', 'bonggil.eating', '"I\'m Bonggil" (xem tay 24/10)'),   # @Bonggil
    'UCfw6CRDOg5xQsB-2QNC_KUA': ('bo', 'thesketchreal', 'chính chủ Sketch (Twitch TheSketchReal) (xem tay 24/10)'),   # @Sketchh
    'UC1HL3TABt6QGd_P857BH_CA': ('bo', 'evboshorts', '"Evbo on YouTube" (xem tay 24/10)'),   # @Evbo
    'UC0GbKJaeEN9k5CG1NLbN6Ow': ('bo', 'idksterlingfn', 'chính chủ IdkSterling (xem tay 24/10)'),   # @IdkSterling
    'UCynwovpW9K7N4UDyhLKXDwg': ('giu', None, '@doritos là hãng snack, khác (xem tay 24/10)'),   # @DoritosReaction
    'UCMpVQVKYRb_xXnevxQjYepQ': ('bo', 'louis.gantus', 'chính chủ Louis Gantus (xem tay 24/10)'),   # @louisgantus
    'UCRBpynZV0b7ww2XMCfC17qg': ('bo', 'badfriends.podcast', 'trang clip Bad Friends 1M (podcast, cần nghe lời) (xem tay 24/10)'),   # @BadFriends
    'UCFrj6EBhnHlWqmvuwH1Ue4g': ('bo', 'lachlanfairbairn', 'Lachlan Fairbairn tích xanh = chủ Fairbairn Films (xem tay 24/10)'),   # @FairbairnFilms
    'UCpIQa_A6HxHJr5dXgmJ3Q3w': ('bo', 'simon.brea', 'chính chủ Simon Brea (xem tay 24/10)'),   # @simonbreaofficial
    'UCAa6ya4zKoWpsDQ0184SuOw': ('bo', 'money_bag_bunda', '"Go follow our YouTube" (xem tay 24/10)'),   # @moneybagbunda
    'UCxc0c4cOfFmSUnzX9uY7Jww': ('bo', 'yourboyfj', '"Visit my YouTube channel" (xem tay 24/10)'),   # @FrankJames
    'UCeoVqz9aMJv1wrxNSQgk7kw': ('bo', 'solehcalligraphy', 'chính chủ Soleh Calligraphy (xem tay 24/10)'),   # @solehyucalligraphy
    'UCo6VVJ2-Tr9xq8luJR5NiVA': ('bo', 'chiaraasmrreal', 'chính chủ Chiara ASMR (xem tay 24/10)'),   # @ChiaraASMR
    'UC09IvZwjpunzrdHH1EHok-w': ('giu', None, 'acc funny animals chung chung (xem tay 24/10)'),   # @FeelingsFactory
    'UCyzGHKIJjYT-H0x_bzP52SQ': ('giu', None, 'Gossip Goblin là người khác (xem tay 24/10)'),   # @TheGBLN
    'UC6yowo_Ul7FUHiDAzn1afzg': ('bo', 'regtoofunny', 'chính chủ Regtoofunny 1,6M (xem tay 24/10)'),   # @Regtoofunny
    'UCmnPsyey2_EHuEEcp8-mlWg': ('bo', 'loganlisle', 'chính chủ DockTok 2,8M (xem tay 24/10)'),   # @DockTok
    'UCVB8FDkr76WRVEW_9LHM6dg': ('bo', 'stinkbellla', 'chính chủ stinkella ("i post on YouTube now") (xem tay 24/10)'),   # @stinkella
    'UCQwPUSPknj4F_BL7iZOmhQA': ('bo', 'indotruckid', '"video lengkap ada di chanel youtube Indo Truck ID" (xem tay 24/10)'),   # @IndoTruckID
    'UCJaCuWnisSqqLIKyK-2y-Zw': ('bo', 'long3dprinting', 'chính chủ Long 3D Printing (xem tay 24/10)'),   # @long3dprinting
    'UCuuBWFxUKRIu58PUcRhUWcA': ('giu', None, 'Kim Duyên là ca sĩ khác (xem tay 24/10)'),   # @RanksUp-l2o
    'UCw9E2RkF4oeLrD-zE6AAITA': ('giu', None, 'trang meme Indonesia khác (xem tay 24/10)'),   # @TopFunnyMemes
    'UCVIUCxpA7qEWMq-pKlA--7g': ('giu', None, 'acc funny animals chung chung (xem tay 24/10)'),   # @funnyanimals181
    'UCe-b2RIMk2NCxAIepv1jDzg': ('giu', None, 'trang Penteados chung chung (xem tay 24/10)'),   # @penteadosdiy_
    'UCwzmCJqTLRkD-z_ALBjtzrA': ('bo', 'hotwheels', 'kênh Hot Wheels Đức của hãng Mattel (xem tay 24/10)'),   # @HotWheelsDeutschland
    'UC7sRXzSgX4E_uKIaORWrPug': ('bo', 'funnyanimalw0rld', 'cùng tên Funny Animal World (xem tay 24/10)'),   # @funnyanimalswooorld
    'UC45KnYccSuzWTzNaia0wFqw': ('giu', None, 'trang đăng lại chung chung (xem tay 24/10)'),   # @FunnyPetDog1
    'UCENnzONlfbZGLIo1OJxVVfA': ('giu', None, '@officialrankmaster là diễn viên hài, không rõ cùng chủ (xem tay 24/10)'),   # @RankMaster12345
    'UCHMDesjU8ac-DvnpGjEc8zA': ('bo', 'burnslime', 'chính chủ Burn Slime 3,5M (xem tay 24/10)'),   # @burnslime
    'UCWOzaS7fovmKF3usBys2PTA': ('giu', None, 'các acc drawing là người khác (xem tay 24/10)'),   # @simdrawing
    'UCUITlHmY24-nZ3eGW9beWpg': ('bo', 'nijheaaniah', 'chính chủ Nijhea 1M (xem tay 24/10)'),   # @nijheaanyha
    # --- 05/11/2026: người dùng chốt 10 kênh 'xem' (kho 100k–500k): bỏ 2, giữ 8 ---
    'UCx7yZrP5CT4tXSjJRsKx_kw': ('bo', 'designs.by.donnie', 'chính chủ Designs by Donnie 1,7M (người dùng chốt 05/11)'),   # @DesignsbyDonnie
    'UCGPhO55pAoFav7laqf3U-kQ': ('bo', 'jaeseopapercraft', 'chính chủ Jaeseo Papercraft 195k (người dùng chốt 05/11)'),   # @JaeseoPapercraft
    'UCV3ISQF0oDWuLVFZ5q7u7TA': ('giu', None, '@woodworking878 là acc quảng cáo chung (người dùng chốt 05/11)'),   # @IDCWoodcraft
    'UCoT8AFz1pE3xeK68q2dOPKA': ('giu', None, '@realslyrite là người lồng tiếng anime, khác người (người dùng chốt 05/11)'),   # @SailriteWorkbench
    'UCEG2kLhJoFJD1dxVR8-h7HA': ('giu', None, '@easy.craf tiếng Myanmar, khác người (người dùng chốt 05/11)'),   # @EasyKidsCraft
    'UCAfzSKVxskrw0N5qt5CNkTA': ('giu', None, '@lego tích xanh là hãng LEGO, legohipe là kênh fan Việt (người dùng chốt 05/11)'),   # @legohipe
    'UC3gFIMCLhcZkEOhbGOdDl9w': ('giu', None, '@easypeasyar tiếng Ả Rập, khác người (người dùng chốt 05/11)'),   # @Easypeasyandfun
    'UCcE5zSk3OxOlR5GM_2zb60w': ('giu', None, '@easyorigamibr/@easy_origami01 tên chung chung (người dùng chốt giữ 05/11)'),   # @EASY-ORIGAMI
    'UCk7fXB7wMLCrWw5uujuh5xg': ('giu', None, '4 acc origami tên chung chung (người dùng chốt giữ 05/11)'),   # @origamiarteasy
    'UCsVSyGpwtWA73uah4Wa8a7w': ('giu', None, '@kidscraftbarn tên gần giống (người dùng chốt giữ 05/11)'),   # @KIDScrafts
    # --- 05/11/2026: người dùng chốt 19 kênh 'xem' (kho 100k–500k, đợt 2): bỏ 4, giữ 15 ---
    'UCDulKGuVhHmRzikYCQ8Aa3Q': ('bo', 'gabitoysasmar', '@gabitoysasmar 108k cùng tên, bio "my new account" (người dùng chốt bỏ 05/11)'),   # @gabitoysASMR
    'UCKrmuPD_1zWor70lKcCMxYw': ('bo', 'ramijabalisalon', 'chính chủ Rami Jabali Hair Salon 603k (người dùng chốt bỏ 05/11)'),   # @ramijabali-hairsalon
    'UC1yejTEJ4V5GKmWr7y5U8ug': ('bo', 'glowjournalmamata', 'chính chủ Glow Journal Mamata 205k (người dùng chốt bỏ 05/11)'),   # @Glowjournalmamata
    'UCyVG78NQ2DbGYQUC5FxcpVg': ('bo', 'amazingnature70', '3 acc Amazing Nature 115k–624k cùng tên (người dùng chốt bỏ 05/11)'),   # @Amazingnature377
    'UC-Xp6N8_BOfte-H5ve_F45g': ('giu', None, '@car.toys34 chỉ khớp tên chung "Car Toys" (người dùng chốt 05/11)'),   # @CarShortsToys
    'UCaRavdSDtNXBydJ8qCUJ1aQ': ('giu', None, '@bebefinn_official là kênh khác (người dùng chốt 05/11)'),   # @SpongePlushiesYT
    'UC4ERtvD_IIKrfBW-yVFZWkQ': ('giu', None, '@graceandglow.id là thương hiệu khác (người dùng chốt 05/11)'),   # @GracefulGlowtips-f1r
    'UC9GzxSYh-Ha3kkC0zfXb5oQ': ('giu', None, '@verygoodgardening là kênh khác (người dùng chốt 05/11)'),   # @GardenTalkwithMrGrowIt
    'UCRuCMNZkWer5sEK1WbpNCvQ': ('giu', None, '@taylorswift chỉ khớp chữ Taylor (người dùng chốt 05/11)'),   # @TaylorCutz-y9n
    'UCfa9hkgsTHfK8bpDoiQZI5g': ('giu', None, '5-Minute Crafts là hệ kênh khác (người dùng chốt 05/11)'),   # @5-minute-projects
    'UCmfqQVQpat_4Zm-LpS9jOCg': ('giu', None, '@blushcrunch_official không liên quan (người dùng chốt 05/11)'),   # @dansgardeningtips
    'UCZth6S6jzPeAf2_czpfddGg': ('giu', None, '@originalideas là kênh hài khác nội dung (người dùng chốt 05/11)'),   # @OriginalIdeas
    'UCL2I18-bwQL8zL_LQraw6WA': ('giu', None, '@honeyhazeasmr là người khác (người dùng chốt 05/11)'),   # @honeytoysASMR
    'UC3KGEFHQ43ztjZ1T8lZg0Hw': ('giu', None, 'TikTok khớp không chính chủ; tiêu đề mẫu lệch chủ đề makeover (người dùng vẫn lấy)'),   # @ExtremeMakeoverHomeEdition
    'UC3Q4wMX2OgZeIGOBKC2xdTQ': ('giu', None, '@barneythedinosaur không liên quan (người dùng chốt 05/11)'),   # @BackyardDesignGuy
    'UChY3UAuQIXnjyvW4t4R6W7A': ('giu', None, '@gardencare0 tên chung, cho là người khác (người dùng chốt 05/11)'),   # @GardenCareGuru
    'UC8uYTGSAMlJmznQ77CIcnoQ': ('giu', None, '@nnt.love.asmr là người khác (người dùng chốt 05/11)'),   # @VirgoLoveToyASMR
    'UCUIDW-rl7h2UV2j8rXqvBsA': ('giu', None, '@lovethasmr khác tên khác nội dung (người dùng chốt 05/11)'),   # @LovetoysASMR1
    'UCZUnnt32yurPuepH--IiS2g': ('giu', None, '@kbeautypalace22 152k bio trống — người dùng chốt dùng được'),   # @BeautyPalaceNew
    # 26/11 ngách quân sự, người dùng "Đồng ý đề xuất":
    'UCs6bj7e__tT_m3s8xxhazhA': ('giu', None, '@muzzinfantryfit là lính đăng clip cá nhân, không phải chủ kênh (người dùng chốt 26/11)'),   # @usarmy
    'UC5bu8qvD-y0eo2A6yLfvr3A': ('giu', None, '@us.military100/@usano102... là nick đăng lại, không chính chủ (người dùng chốt 26/11)'),   # @USAMilitaryChannel
    'UCcI_HSoXkOlxyXME6NMIIzA': ('giu', None, '@usatoday/@usnews là báo khác, chỉ trùng chữ US (người dùng chốt 26/11)'),   # @USDefenseNews
    'UCDyII1TpPbIDS_PqnvTpMKA': ('giu', None, '@usmilitaryaviation/@us.military100... là nick đăng lại (người dùng chốt 26/11)'),   # @USMilitary_
    'UCnZJt7yQw5IztVwe-Dscd-Q': ('bo', 'theoperationsroomshort', 'TikTok gần trùng tên 216k fl — có kênh tương tự thì không lấy (người dùng chốt 26/11)'),   # @TheOperationsRoom
}
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36'


def gon(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]', '', s.lower())


def ten_loi(ten):
    """Tên kênh bỏ chữ phụ (Shorts, Official, TV...) và phần trong ngoặc / sau dấu gạch: 'Rural Cuisine (Shorts)' → 'Rural Cuisine'."""
    x = re.split(r'\s[-|–]\s', re.sub(r'\(.*?\)', '', ten or ''))[0]
    return re.sub(r'\s+', ' ', re.sub(TU_PHU, '', x, flags=re.I)).strip()


def kenh_can_kiem():
    """Kênh đạt (dòng cuối danh_gia) chưa giao, chưa bỏ, có sub >= SUB_MIN; sub lớn trước."""
    dd, bo = t.da_giao(), t.doc_bo()   # chưa giao profile máy này / máy khác
    dat = [k for k in {k['cid']: k for k in t.doc_jsonl(t.DANH_GIA)}.values() if k.get('dat')]
    return sorted((k for k in dat if (k.get('sub') or 0) >= SUB_MIN and k['cid'] not in dd and k['cid'] not in bo),
                  key=lambda k: -k['sub'])


def ten_mxh(k):
    """Tên tài khoản trong link MXH / kênh YouTube khác ghi trên trang About: instagram.com/camman.18 → camman.18."""
    ra = []
    for l in k.get('links') or []:
        m = re.match(r'(?:www\.)?(?:instagram\.com/|twitter\.com/|x\.com/|twitch\.tv/|youtube\.com/(?:@|c/|user/)?)([A-Za-z0-9._-]{3,30})', l or '')
        if m and m.group(1).lower() not in ('channel', 'watch', 'share', 'p', 'reel') and gon(m.group(1)) not in [gon(x) for x in ra]:
            ra.append(m.group(1).rstrip('.'))
    return ra[:3]


def giong(tk, k):
    """Tài khoản TikTok tk có phải của kênh k? Tên hoặc @ trùng hẳn (>= 3 ký tự, vd ZHC) / chứa nhau (phần chung >= 70%
    chuỗi dài) / gần giống (>= 0.8) với tên kênh, @ kênh hoặc tên MXH; hoặc bio nhắc tới chúng. Lần 1 so lỏng hơn nên
    nhận nhầm @codyko cho "Cody Shorts", @roblox cho "Roblox Tayfa". Chỉ là lọc thô: tích xanh nào cũng xem lại bằng mắt."""
    goc = {x for x in [gon(k.get('ten')), gon(ten_loi(k.get('ten'))), gon(k.get('handle'))] + [gon(x) for x in ten_mxh(k)]
           if len(x) >= 3}
    for g in goc:
        for a in (gon(tk.get('ten')), gon(tk.get('u'))):
            if a == g: return True
            if min(len(a), len(g)) < 4: continue
            ngan, dai = sorted((a, g), key=len)
            if ngan in dai and len(ngan) >= 0.7 * len(dai): return True
            if len(ngan) >= 6 and SequenceMatcher(None, a, g).ratio() >= 0.8: return True   # 'cody'/'codyko' = 0.8
        if len(g) >= 6 and g in gon(tk.get('bio')): return True
    return False


def _mo_trinh_duyet(p, headless=True):
    """Mo Chromium voi fallback Chrome/Edge co san tren may (tranh loi thieu headless-shell)."""
    args = ['--disable-blink-features=AutomationControlled']
    loi_cuoi = None
    for kieu in ("chrome", "msedge", None):
        try:
            kw = {"headless": headless, "args": args}
            if kieu: kw["channel"] = kieu
            return p.chromium.launch(**kw)
        except Exception as e:
            loi_cuoi = e
    raise loi_cuoi


# ---------- gọi mạng ----------
class TikTok:
    def __init__(self, p):
        self.p, self.b = p, None
        self.moi()

    def moi(self):
        if self.b: self.b.close()
        self.b = _mo_trinh_duyet(self.p, headless=True)
        self.pg = self.b.new_context(locale='en-US', user_agent=UA).new_page()

    def tim(self, q):
        """Ô tìm kiếm người dùng → [{u, ten, follower, xanh, bio}] (top 10). Không có JSON (bị chặn) thì raise."""
        with self.pg.expect_response(lambda r: '/api/search/user/full' in r.url, timeout=40000) as ri:
            self.pg.goto('https://www.tiktok.com/search/user?q=' + urllib.parse.quote(q) + '&lang=en',
                         wait_until='domcontentloaded', timeout=45000)
        d = ri.value.json()
        if d.get('status_code') not in (0, None): raise RuntimeError(f"tìm kiếm status_code {d.get('status_code')}")
        ra = []
        for x in d.get('user_list') or []:
            u = x['user_info']
            ra.append(dict(u=u.get('unique_id'), ten=u.get('nickname'), follower=u.get('follower_count'),
                           xanh=u.get('custom_verify') or u.get('enterprise_verify_reason') or '', bio=(u.get('signature') or '')[:150]))
        return ra

    def ho_so(self, u):
        """Trang hồ sơ @u → dict như tim() hoặc None nếu không có tài khoản."""
        self.pg.goto(f'https://www.tiktok.com/@{u}?lang=en', wait_until='domcontentloaded', timeout=45000)
        self.pg.wait_for_selector('#__UNIVERSAL_DATA_FOR_REHYDRATION__', state='attached', timeout=20000)
        d = json.loads(self.pg.inner_html('#__UNIVERSAL_DATA_FOR_REHYDRATION__'))['__DEFAULT_SCOPE__'].get('webapp.user-detail', {})
        if d.get('statusCode') not in (0, 10222) or not d.get('userInfo', {}).get('user'):
            return None   # 10221 không có, 10223 (@camman18) / 209002 không xem được: không phải tài khoản đang hoạt động
        us, st = d['userInfo']['user'], d['userInfo'].get('stats', {})
        return dict(u=us.get('uniqueId') or u, ten=us.get('nickname'), follower=st.get('followerCount'),
                    xanh='verified' if us.get('verified') else '', bio=(us.get('signature') or '')[:150])


_ddg_cuoi = [0.0]


def ddg(q):
    """@ TikTok trong kết quả DuckDuckGo, None nếu vẫn bị chặn (202) sau 4 lần: kết quả ghi 'ddg lỗi', không dừng cả kênh."""
    from curl_cffi import requests as cr
    for lan in range(4):
        time.sleep(max(0, _ddg_cuoi[0] + 8 - time.time()) + 30 * lan * lan)   # lần 1 hỏi DDG mỗi ~25 s vẫn bị 202
        _ddg_cuoi[0] = time.time()
        cong = 'https://html.duckduckgo.com/html/?q=' if lan % 2 == 0 else 'https://lite.duckduckgo.com/lite/?q='
        r = cr.Session(impersonate='chrome').get(cong + urllib.parse.quote(q), timeout=30)
        if r.status_code == 200: break
    else:
        return None
    ra = []
    for u in re.findall(r'tiktok\.com(?:%2F|/)(?:%40|@)([A-Za-z0-9._]+)', r.text):
        u = u.rstrip('.')
        if u.lower() not in [x.lower() for x in ra]: ra.append(u)
    return ra


def kiem(tt, k):
    tk, nguon, mxh = {}, [], ten_mxh(k)
    hoi = {}   # bỏ câu tìm trùng (so chuỗi gọn), giữ thứ tự
    for x in [k.get('ten'), ten_loi(k.get('ten')), (k.get('handle') or '').lstrip('@')] + mxh:
        if x and len(gon(x)) >= 2: hoi.setdefault(gon(x), x)
    for q in hoi.values():
        try:
            for x in tt.tim(q):
                tk.setdefault(x['u'].lower(), dict(x, nguon=f'tìm "{q}"'))
            nguon.append(f'tìm "{q}"')
        except RuntimeError as e:   # 403 riêng một từ khoá (22/10: "Cat Memes Hub"), từ khoá khác vẫn tìm được
            if '403' not in str(e): raise
            nguon.append(f'tìm "{q}" bị chặn')
        time.sleep(2)
    if all(n.endswith('bị chặn') for n in nguon): raise RuntimeError('mọi từ khoá tìm kiếm đều bị chặn (403)')
    q = f'{ten_loi(k.get("ten")) or k.get("ten")} tiktok'
    tu_ddg = ddg(q) if (k.get('sub') or 0) >= SUB_DDG else []
    moi = [u for u in dict.fromkeys([x for x in mxh if re.fullmatch(r'[A-Za-z0-9._]+', x)] + (tu_ddg or []))
           if u.lower() not in tk][:8]
    nguon.append((f'DDG "{q}"' + (' lỗi' if tu_ddg is None else f' ({len(tu_ddg)} @)') if (k.get('sub') or 0) >= SUB_DDG
                  else 'không hỏi DDG (< 1 triệu sub)') + f', mở {len(moi)} hồ sơ')
    for u in moi:
        x = tt.ho_so(u)
        if x: tk[x['u'].lower()] = dict(x, nguon='hồ sơ')
        time.sleep(1.5)
    for x in tk.values(): x['giong'] = giong(x, k)
    xanh = [x for x in tk.values() if x['xanh']]
    chu = [x for x in tk.values() if x['giong'] and not x['xanh'] and (x['follower'] or 0) >= FL_CHU]
    kl = 'bo' if any(x['giong'] for x in xanh) else 'xem' if xanh or chu else 'giu'
    lon = lambda ds: sorted(ds, key=lambda x: -(x['follower'] or 0))
    return dict(cid=k['cid'], handle=k.get('handle'), ten=k.get('ten'), sub=k.get('sub'), link=t.link(k),
                ket_luan=kl, xanh=lon(xanh), chu=lon(chu), so_tk=len(tk), nguon=nguon, ddg_loi=tu_ddg is None,
                luc=time.strftime('%Y-%m-%d %H:%M'))


def chay():
    from playwright.sync_api import sync_playwright
    os.makedirs(OUT, exist_ok=True)
    xong = {x['cid'] for x in t.doc_jsonl(KQ)}
    tat = kenh_can_kiem()
    ds = [k for k in tat if k['cid'] not in xong]
    print(f'Tìm TikTok theo tên: {len(tat)} kênh đạt chưa giao >= {SUB_MIN:,} sub, đã kiểm {len(tat) - len(ds)}, còn {len(ds)}', flush=True)
    if not ds: return
    with sync_playwright() as p:
        tt = TikTok(p)
        for i, k in enumerate(ds, 1):
            for lan in range(3):
                try:
                    kq = kiem(tt, k); break
                except Exception as e:
                    print(f'  lỗi {k.get("handle")} lần {lan + 1}: {type(e).__name__} {str(e)[:120]} → trình duyệt mới, nghỉ {60 * (lan + 1)}s', flush=True)
                    time.sleep(60 * (lan + 1)); tt.moi()
            else:
                print(f'!!! bỏ qua {k.get("handle")} (lỗi 3 lần), chạy lại sau', flush=True); continue
            with open(KQ, 'a', encoding='utf-8') as f: f.write(json.dumps(kq, ensure_ascii=False) + '\n')
            x = ', '.join(f"@{a['u']} ({a['ten']}, {a['follower']:,} fl{'' if a['giong'] else ', tên khác'})" for a in kq['xanh'][:3])
            print(f"[{i}/{len(ds)}] {kq['ket_luan'].upper():4} {k.get('handle')} ({k.get('sub'):,} sub) {x}", flush=True)
        tt.b.close()


def doc_quyet_dinh():
    """Doc quyet dinh tu JSON (bo sung cho QUYET_DINH trong code; khong can sua file .py)."""
    if not os.path.exists(QUYET_DINH_JSON):
        try:
            os.makedirs(OUT, exist_ok=True)
            tam = QUYET_DINH_JSON + '.tmp'
            with open(tam, 'w', encoding='utf-8') as f:
                json.dump({k: list(v) for k, v in QUYET_DINH.items()}, f, ensure_ascii=False, indent=1)
            os.replace(tam, QUYET_DINH_JSON)
        except OSError:
            pass
    try:
        with open(QUYET_DINH_JSON, encoding='utf-8') as f:
            d = json.load(f) or {}
            return {k: chuan_quyet_dinh(v) for k, v in d.items() if isinstance(v, (list, tuple)) and len(v) >= 3}
    except (OSError, ValueError):
        return {}


def chuan_quyet_dinh(v) -> tuple:
    """Dua 1 quyet dinh ve dung 3 cot (kl, tk_bo, ghi_chu).
    20/12: kho_chung gop 2 may tung coi gia tri la danh sach → noi 2 ban vao nhau (4-6 cot) → ket_qua() vo,
    gan kenh nick moi dung. Ban noi: may nao noi 'bo' thi 'bo' thang (an toan ban quyen), ghi chu lay cai sau cung."""
    v = list(v)
    if len(v) == 3:
        return tuple(v)
    if 'bo' in v:
        tk = next((x for x in v[v.index('bo') + 1:] if isinstance(x, str) and x.startswith('@')), None)
        return ('bo', tk or (v[1] if v[0] == 'bo' else None), str(v[-1]))
    return (v[0], v[1], str(v[-1]))


def luu_quyet_dinh(cap_nhat: dict):
    """Gop {cid: (kl, tk_bo, ghi_chu)} vao data/tich_xanh_2210/quyet_dinh.json."""
    os.makedirs(OUT, exist_ok=True)
    d = {k: list(v) for k, v in QUYET_DINH.items()}
    d.update({k: list(v) for k, v in doc_quyet_dinh().items()})
    for cid, v in cap_nhat.items():
        d[cid] = list(v)
    tam = QUYET_DINH_JSON + '.tmp'
    with open(tam, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tam, QUYET_DINH_JSON)


def ket_qua():
    """{cid: kết quả} với kết luận cuối (QUYET_DINH + quyet_dinh.json đè lên 'xem')."""
    kq = {x['cid']: x for x in t.doc_jsonl(KQ)}
    for x in kq.values():
        if x['ket_luan'] == 'chu_lon': x['ket_luan'] = 'xem'   # 22/10 'chu_lon' = giữ; từ 23/10 phải xem lại
    tat_qd = {**QUYET_DINH, **doc_quyet_dinh()}
    for cid, (kl, u, ghi) in tat_qd.items():
        if cid in kq: kq[cid].update(ket_luan=kl, tk_bo=u, ghi_chu=ghi)
    return kq


def _an_toan_khac_chu(x):
    """True neu cac tai khoan TikTok tim thay KHONG giong ten/handle/MXH cua kenh."""
    if x.get('chu'):
        return False
    xanh = x.get('xanh') or []
    if not xanh:
        return True
    if any(a.get('giong') for a in xanh):
        return False
    tu_goc = set(re.findall(r'[a-z]{5,}', f"{x.get('ten') or ''} {x.get('handle') or ''}".lower()))
    tu_goc -= {'shorts', 'official', 'channel', 'videos', 'gaming', 'family', 'daily', 'world', 'story', 'facts', 'funny', 'magic', 'music', 'studio'}
    goc = [gon(x.get('ten')), gon(ten_loi(x.get('ten'))), gon(x.get('handle'))]
    goc = [g for g in goc if len(g) >= 4]
    for a in xanh:
        cand = [gon(a.get('u')), gon(a.get('ten'))]
        for c in cand:
            if not c: continue
            if any(w in c for w in tu_goc): return False
            for g in goc:
                if len(g) >= 5 and (g in c or c in g): return False
                if SequenceMatcher(None, g, c).ratio() >= 0.55: return False
    return True


def tu_giai_quyet_xem(that=False):
    """Tu dong duyet 'giu' cho cac kenh 'xem' ro rang khong trung chu (xanh giong=False, chu=[])."""
    kq = ket_qua()
    xem_ds = [x for x in kq.values() if x.get('ket_luan') == 'xem']
    giu_tu_dong = {}
    con_lai = []
    for x in xem_ds:
        if _an_toan_khac_chu(x):
            xanh_mo_ta = '; '.join(f"@{a.get('u')}" for a in (x.get('xanh') or [])[:3]) or '-'
            giu_tu_dong[x['cid']] = ('giu', None, f'tu giai xem: tich xanh khac ten ({xanh_mo_ta})')
        else:
            con_lai.append(x)
    print(f"Kenh 'xem' hien tai: {len(xem_ds)} | Du dieu kien tu dong 'giu' an toan: {len(giu_tu_dong)} | Con lai cho AI/nguoi: {len(con_lai)}")
    for x in xem_ds:
        if x['cid'] in giu_tu_dong:
            print(f"  GIU {x.get('handle')} ({x.get('sub'):,} sub): {giu_tu_dong[x['cid']][2]}")
    if that and giu_tu_dong:
        luu_quyet_dinh(giu_tu_dong)
        print(f"Da ghi {len(giu_tu_dong)} quyet dinh vao {QUYET_DINH_JSON}")
    elif not that:
        print("(THU) Them --that de ghi quyet_dinh.json")
    return giu_tu_dong, con_lai


def kiem_http(k):
    """Kiem tich xanh / chinh chu bang HTTP (tim_link_yt.tiktok + ddg) — khong dung Playwright headless."""
    tk, nguon, mxh = {}, [], ten_mxh(k)
    ung = []
    for u in list(t.bien_the(k.get('handle'), k.get('ten'))) + mxh:
        u = str(u or '').strip().lstrip('@')
        if u and re.fullmatch(r'[A-Za-z0-9._]+', u) and u.lower() not in [x.lower() for x in ung]:
            ung.append(u)
    q = f'{ten_loi(k.get("ten")) or k.get("ten")} tiktok'
    tu_ddg = ddg(q)
    if tu_ddg:
        for u in tu_ddg:
            if u and re.fullmatch(r'[A-Za-z0-9._]+', u) and u.lower() not in [x.lower() for x in ung]:
                ung.append(u)
        nguon.append(f'DDG "{q}" ({len(tu_ddg)} @)')
    else:
        nguon.append(f'DDG "{q}" {"loi" if tu_ddg is None else "0 @"}')
    ung = ung[:6]
    nguon.append(f'HTTP {len(ung)} @')
    for u in ung:
        try:
            co, info = t.tiktok(u)
        except Exception as e:
            nguon.append(f'@{u} loi:{type(e).__name__}')
            continue
        if not co or not info:
            continue
        a = dict(
            u=info.get('u') or u,
            ten=info.get('ten') or '',
            follower=info.get('follower'),
            xanh='verified' if info.get('xanh') else '',
            bio=(info.get('bio') or '')[:150],
            video=info.get('video'),
            nguon=info.get('nguon') or 'http',
        )
        tk[a['u'].lower()] = a
        time.sleep(0.5)
    for x in tk.values():
        x['giong'] = giong(x, k)
    xanh = [x for x in tk.values() if x['xanh']]
    chu = [x for x in tk.values() if x['giong'] and not x['xanh'] and (x['follower'] or 0) >= FL_CHU]
    chinh_chu_nho = [
        x for x in tk.values()
        if x['giong'] and not x['xanh']
        and ((x.get('follower') or 0) >= 5000
             or ('youtube' in (x.get('bio') or '').lower() and (x.get('video') or 0) >= 3))
    ]
    kl = 'bo' if (any(x['giong'] for x in xanh) or chinh_chu_nho) else ('xem' if (xanh or chu) else 'giu')
    lon = lambda ds: sorted(ds, key=lambda x: -(x['follower'] or 0))
    return dict(
        cid=k['cid'], handle=k.get('handle'), ten=k.get('ten'), sub=k.get('sub'), link=t.link(k),
        ket_luan=kl, xanh=lon(xanh), chu=lon(chu), gan=lon(chinh_chu_nho), so_tk=len(tk), nguon=nguon, ddg_loi=tu_ddg is None,
        luc=time.strftime('%Y-%m-%d %H:%M'),
    )


def soat_kho(toi_da=60, uu_tien=None):
    """Soat tich xanh cho kenh >=100k sub trong kho dang ket None bang HTTP, uu tien ngach thang & sub nho."""
    import kho_kenh as kk
    os.makedirs(OUT, exist_ok=True)
    # 22/12: chi soat kenh da qua moi bo loc khac (truoc day ~1/3 luot phi vao kenh soat xong van bi loai);
    # xep: ngach dang keo fl tren nick minh → kenh <1 trieu sub truoc (>1 trieu chi ~30% GIU) → sub nho
    uu = tuple(uu_tien or ('nha cua', 'cong trinh', 'meo vat', 'ren - thu cong', 'xe - may', 'quan su', 'sinh ton', 've - nghe thuat',
                           'in 3D', 'nha may', 'cong viec nguy hiem', 'xep hang', 'nau an', 'ao thuat', 'satisfying', 'thu cung', 'trang trai', 'noi that', 'hai'))
    ung = []
    for k in kk.da_duyet(kk.kho(cho_soat=True)):
        cd = k.get('chu_de') or ''
        bac = next((i for i, u in enumerate(uu) if u in cd), len(uu))
        ung.append(((k.get('sub') or 0) >= 1_000_000, bac, k.get('sub') or 0, k))
    ung.sort(key=lambda x: x[:3])
    ds = [x[3] for x in ung[:toi_da]]
    print(f"Soat kho tich xanh (HTTP): {len(ung)} kenh chua soat -> chay {len(ds)} kenh uu tien")
    if not ds: return 0
    done = 0
    for i, k in enumerate(ds, 1):
        try:
            kq = kiem_http(k)
        except Exception as e:
            print(f'  loi {k.get("handle")}: {type(e).__name__} {str(e)[:120]}', flush=True)
            continue
        with open(KQ, 'a', encoding='utf-8') as f: f.write(json.dumps(kq, ensure_ascii=False) + '\n')
        done += 1
        print(f"[{i}/{len(ds)}] {kq['ket_luan'].upper():4} {k.get('handle')} ({k.get('sub') or 0:,} sub) | {kq['so_tk']} tk", flush=True)
    return done


def tong_ket():
    kq = ket_qua()
    from collections import Counter
    print(Counter(x['ket_luan'] for x in kq.values()), f'/ {len(kq)} kênh đã kiểm')
    for kl in ('bo', 'xem', 'giu'):
        print(f'\n===== {kl.upper()} =====')
        for x in kq.values():
            if x['ket_luan'] != kl: continue
            tk = '; '.join(f"@{a['u']} ({a['ten']}, {a['follower']:,} fl, {a['xanh'] or 'không tích'}{'' if a['giong'] else ', TÊN KHÁC'})"
                           for a in (x['xanh'] + x.get('chu', []))[:4])
            print(f"{x['cid']}  {x['handle']} | {x['ten']} | {x['sub']:,} sub | {tk or '-'}{' | DDG LỖI' if x.get('ddg_loi') else ''}"
                  + (f" | XEM LẠI: {x['ghi_chu']}" if x.get('ghi_chu') else ''))


def xuat_xlsx(kq):
    """Bảng kết quả từng kênh → data/tich_xanh_2210/kiem_tich_xanh_<n>_kenh.xlsx (BỎ tô đỏ)."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    ten_kl = {'bo': 'BỎ – có TikTok tích xanh / chính chủ lớn', 'xem': 'CHỜ XEM LẠI (đang để trong link_BO)', 'giu': 'GIỮ'}
    tk = lambda ds: '; '.join(f"@{a['u']} ({a['ten']}, {a['follower']:,} fl)" for a in ds[:4])
    wb = Workbook(); ws = wb.active; ws.title = 'Kiểm tích xanh'
    ws.append(['Link', 'Tên kênh', 'Sub', 'Kết luận', 'TikTok tích xanh tìm thấy', 'TikTok >= 100k gần tên (chưa tích)', 'Ghi chú xem lại'])
    for c in ws[1]: c.font = Font(bold=True)
    do = PatternFill('solid', fgColor='FFC7CE')
    for x in sorted(kq.values(), key=lambda x: ({'bo': 0, 'xem': 1, 'giu': 2}[x['ket_luan']], -x['sub'])):
        ws.append([x['link'], x['ten'], x['sub'], ten_kl[x['ket_luan']], tk(x['xanh']), tk(x.get('chu', [])), x.get('ghi_chu', '')])
        if x['ket_luan'] == 'bo':
            for c in ws[ws.max_row]: c.fill = do
    for col, w in zip('ABCDEFG', (55, 32, 12, 30, 70, 70, 60)): ws.column_dimensions[col].width = w
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions
    f = os.path.join(OUT, f'kiem_tich_xanh_{len(kq)}_kenh.xlsx')
    wb.save(f)
    return f


def ghi_bo():
    """Kết luận → link_BO.json (nguon 'tich_xanh'): 'bo' bỏ hẳn, 'xem' chưa quyết định tạm bỏ "chờ xem lại",
    'giu' gỡ khỏi link_BO nếu trước đó bước này đã ghi."""
    kq, bo = ket_qua(), t.doc_bo()
    tk = lambda a: f"@{a['u']} ({a['ten']}, {a['follower']:,} follower{'' if a['xanh'] else ', chưa tích xanh'})"
    for x in kq.values():
        if x['ket_luan'] == 'giu':
            if bo.get(x['cid'], {}).get('nguon') == 'tich_xanh': bo.pop(x['cid'])
            continue
        if x['ket_luan'] == 'xem':
            ly_do = 'chờ xem lại: TikTok ' + '; '.join(tk(a) for a in (x['xanh'] + x.get('chu', []))[:3])
        else:
            a = next(a for a in x['xanh'] + x.get('chu', []) if a['u'] == x.get('tk_bo') or (not x.get('tk_bo') and a['giong']))
            ly_do = f"TikTok {'tích xanh' if a['xanh'] else 'chính chủ'} {tk(a)}" + (f" – {x['ghi_chu']}" if x.get('ghi_chu') else '')
        bo[x['cid']] = dict(link=x['link'], ngay=x['luc'][:10], ly_do=ly_do, nguon='tich_xanh')
    json.dump(bo, open(LINK_BO, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    con = [x for x in kq.values() if x['ket_luan'] == 'xem']
    print(f'{LINK_BO}: {len(bo)} kênh bỏ; bảng kết quả {xuat_xlsx(kq)}')
    if con:
        print(f'!!! {len(con)} kênh chờ xem lại bằng mắt (--tong-ket, ghi QUYET_DINH rồi --ap-dung):',
              ', '.join(x['handle'] or x['link'] for x in con), flush=True)


def ap_dung():
    ghi_bo()
    t.bao_cao(1000)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--tong-ket', action='store_true')
    ap.add_argument('--ap-dung', action='store_true')
    ap.add_argument('--tu-giai-xem', action='store_true')
    ap.add_argument('--soat-kho', action='store_true')
    ap.add_argument('--so', type=int, default=60)
    ap.add_argument('--that', action='store_true')
    a = ap.parse_args()
    if a.tu_giai_xem: tu_giai_quyet_xem(a.that)
    elif a.soat_kho: soat_kho(a.so)
    elif a.tong_ket: tong_ket()
    elif a.ap_dung: ap_dung()
    else: chay()
