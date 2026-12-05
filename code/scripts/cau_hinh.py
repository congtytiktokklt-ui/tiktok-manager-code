"""Cấu hình riêng của máy này: data/cau_hinh.json, do Claude ghi sau MÀN HỎI ĐÁP lần đầu (skill: references/00_hoi_dap.md).
Script đọc qua doc(); thiếu tệp / thiếu khoá thì dùng giá trị mặc định bên dưới.

    from cau_hinh import doc
    ch = doc(); ch["folder_chinh"]
"""
import json, os

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEP = os.path.join(DA, "data", "cau_hinh.json")
MAC_DINH = {
    "folder_chinh": "",            # tên folder chứa acc đang nuôi ("" = không lọc theo folder)
    "folder_da_ban": "ĐÃ BÁN",     # tên folder acc đã bán (script nhận mọi folder có chữ "BÁN")
    "folder_tat_lich": "tắt lịch", # tên folder acc tắt lịch (script nhận mọi folder có chữ "tắt lịch")
    "tien_to_ten_profile": "Profile_",
    "duoi_mail_khoi_phuc": "",     # Phase 1: mail khôi phục = <tên hotmail><đuôi này>@smvmail.com (2–12 chữ thường/số)
    "so_bai_ngay": 2,
    # Các trường trong file acc giao khách, đúng thứ tự. Khoá hợp lệ: username, mat_khau_tiktok, email, mat_khau_email, email_khoi_phuc
    "truong_ban": ["username", "mat_khau_tiktok", "email", "mat_khau_email", "email_khoi_phuc"],
    "tieu_de_ban": "@Username|TikTok Password|Email|Email Password|Recovery Email",
}


def doc():
    ch = dict(MAC_DINH)
    if os.path.exists(TEP):
        ch.update(json.load(open(TEP, encoding="utf-8")))
    return ch
