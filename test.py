import os
import google.generativeai as genai
from PIL import Image, ImageDraw, ImageFont
import re # Để xử lý chuỗi regex
import io # Để đọc ảnh dưới dạng byte

# --- Cấu hình API Gemini ---
# LẤY API KEY CỦA BẠN TẠI Google AI Studio: https://aistudio.google.com/
# Đặt API Key vào biến môi trường hoặc thay thế trực tiếp vào đây (không khuyến khích cho môi trường production)
# Ví dụ: export GOOGLE_API_KEY="YOUR_API_KEY"
genai.configure(api_key="YOUR_API_KEY")

# Chọn mô hình phù hợp, ví dụ gemini-pro-vision cho tác vụ hình ảnh
model = genai.GenerativeModel('gemini-2.5-flash')

def trich_xuat_thong_tin_cccd_tu_api(duong_dan_anh_cccd):
    """
    Gửi ảnh CCCD đến Gemini API để trích xuất thông tin.

    Args:
        duong_dan_anh_cccd (str): Đường dẫn đến tệp ảnh CCCD.

    Returns:
        dict: Dictionary chứa các thông tin đã trích xuất, hoặc None nếu có lỗi.
    """
    try:
        # Mở ảnh và chuyển đổi sang định dạng có thể gửi qua API (byte stream)
        img_cccd = Image.open(r"C:\UEH_Nam3\AI\Hop_dong_dich_vu\CCCD.jpg").convert("RGB")
        img_byte_arr = io.BytesIO()
        img_cccd.save(img_byte_arr, format='PNG') # Hoặc JPEG
        img_byte_arr = img_byte_arr.getvalue()

        # Chuẩn bị nội dung cho API
        image_part = {
            'mime_type': 'image/png', # Thay đổi nếu bạn lưu dưới dạng JPEG
            'data': img_byte_arr
        }

        # Yêu cầu Gemini API trích xuất thông tin
        # Chúng ta sẽ yêu cầu nó trả về thông tin theo cấu trúc bạn đã cung cấp
        prompt_parts = [
            image_part,
            "Hãy trích xuất các thông tin sau từ căn cước công dân trong ảnh, theo định dạng:\n"
            "**Họ và tên:** [Tên]\n"
            "**Địa chỉ (Quê quán):** [Địa chỉ]\n"
            "**Sinh ngày:** [Ngày/Tháng/Năm]\n"
            "**Số CCCD:** [Số CCCD]\n"
            "**Cấp ngày:** [Ngày/Tháng/Năm]\n"
            "**Tại đâu?:** [Nơi cấp]\n"
            "**Địa chỉ nơi cư trú:** [Địa chỉ cư trú]\n"
            "Nếu không tìm thấy, hãy điền \"Không có\"."
        ]

        print("Đang gửi yêu cầu đến Gemini API...")
        response = model.generate_content(prompt_parts)
        print("Phản hồi từ Gemini API:")
        print(response.text)

        # Xử lý phản hồi từ API để parse thành dictionary
        thong_tin_parsed = {}
        if response.text:
            lines = response.text.split('\n')
            for line in lines:
                # Sử dụng regex để trích xuất key và value
                match = re.match(r'\*\*(.*?):\*\*\s*(.*)', line.strip())
                if match:
                    key_raw = match.group(1).strip()
                    value = match.group(2).strip()

                    # Ánh xạ các key từ phản hồi API sang key chuẩn của chúng ta
                    if "Họ và tên" in key_raw:
                        thong_tin_parsed['ho_ten'] = value
                    elif "Địa chỉ (Quê quán)" in key_raw:
                        thong_tin_parsed['que_quan'] = value
                    elif "Sinh ngày" in key_raw:
                        thong_tin_parsed['ngay_sinh'] = value
                    elif "Số CCCD" in key_raw:
                        thong_tin_parsed['so_cccd'] = value
                    elif "Cấp ngày" in key_raw:
                        thong_tin_parsed['ngay_cap'] = value
                    elif "Tại đâu?" in key_raw:
                        thong_tin_parsed['noi_cap'] = value
                    elif "Địa chỉ nơi cư trú" in key_raw:
                        thong_tin_parsed['noi_cu_tru'] = value
        
        # Thêm địa chỉ liên hệ nếu cần, giả sử nó giống nơi cư trú
        if 'noi_cu_tru' in thong_tin_parsed:
            thong_tin_parsed['dia_chi_lien_he'] = thong_tin_parsed['noi_cu_tru']

        return thong_tin_parsed

    except FileNotFoundError:
        print(f"Lỗi: Không tìm thấy tệp ảnh CCCD tại '{duong_dan_anh_cccd}'")
        return None
    except genai.types.BlockedPromptException as e:
        print(f"Yêu cầu API bị chặn: {e}")
        return None
    except Exception as e:
        print(f"Lỗi khi gọi Gemini API hoặc xử lý phản hồi: {e}")
        return None

def dien_thong_tin_vao_hop_dong(
    duong_dan_hop_dong_goc,
    thong_tin_cccd,
    toa_do_va_kich_thuoc,
    duong_dan_font,
    kich_thuoc_mac_dinh_font=24, # Kích thước font mặc định nếu không được chỉ định
    mau_chu=(0, 0, 0), # Màu chữ đen
    duong_dan_hop_dong_moi="hop_dong_da_dien_thong_tin.png"
):
    """
    Điền thông tin từ CCCD vào ảnh hợp đồng.

    Args:
        duong_dan_hop_dong_goc (str): Đường dẫn đến ảnh hợp đồng gốc (trống).
        thong_tin_cccd (dict): Một dictionary chứa các thông tin từ CCCD.
        toa_do_va_kich_thuoc (dict): Một dictionary định nghĩa vị trí, kích thước font
                                      cho mỗi trường thông tin trên hợp đồng.
        duong_dan_font (str): Đường dẫn đến tệp font (.ttf) bạn muốn sử dụng.
        kich_thuoc_mac_dinh_font (int): Kích thước font mặc định.
        mau_chu (tuple): Bộ ba RGB cho màu chữ (ví dụ: (0, 0, 0) cho màu đen).
        duong_dan_hop_dong_moi (str): Đường dẫn để lưu ảnh hợp đồng sau khi điền.
    """
    if not thong_tin_cccd:
        print("Không có thông tin CCCD để điền. Vui lòng kiểm tra lại.")
        return

    try:
        img = Image.open(r"hop_dong.png").convert("RGB")
        draw = ImageDraw.Draw(img)
    except FileNotFoundError:
        print(f"Lỗi: Không tìm thấy tệp ảnh hợp đồng gốc tại '{duong_dan_hop_dong_goc}'")
        return
    except Exception as e:
        print(f"Lỗi khi mở ảnh hợp đồng gốc: {e}")
        return

    for key, info_config in toa_do_va_kich_thuoc.items():
        # Kiểm tra xem key có trong thong_tin_cccd và không phải là "Không có"
        if key in thong_tin_cccd and thong_tin_cccd[key] != "Không có":
            text_to_write = thong_tin_cccd[key]
            position = info_config['xy']
            font_size = info_config.get('size', kich_thuoc_mac_dinh_font)

            try:
                font = ImageFont.truetype(duong_dan_font, font_size)
                draw.text(position, text_to_write, fill=mau_chu, font=font)
                print(f"Đã điền '{key}': {text_to_write} tại {position} với size {font_size}")
            except FileNotFoundError:
                print(f"Lỗi: Không tìm thấy tệp font tại '{duong_dan_font}'. Vui lòng kiểm tra đường dẫn.")
                return
            except Exception as e:
                print(f"Lỗi khi ghi thông tin '{key}' lên ảnh: {e}")
                continue
        else:
            print(f"Cảnh báo: Không tìm thấy hoặc thông tin '{key}' bị thiếu/không hợp lệ trong dữ liệu CCCD.")

    try:
        img.save(duong_dan_hop_dong_moi)
        print(f"Đã tạo hợp đồng mới tại: {duong_dan_hop_dong_moi}")
    except Exception as e:
        print(f"Lỗi khi lưu ảnh hợp đồng mới: {e}")

# --- Ví dụ sử dụng hoàn chỉnh ---
if __name__ == "__main__":
    # --- Cấu hình đường dẫn ---
    # Đặt ảnh CCCD và ảnh hợp đồng trống vào cùng thư mục với script
    duong_dan_anh_cccd_cua_ban = "CCCD.jpg"  # Đổi tên file CCCD của bạn nếu cần
    duong_dan_hop_dong_goc_cua_ban = "hop_dong.png" # Đổi tên file hợp đồng của bạn nếu cần
    duong_dan_font_cua_ban = "arial.ttf" # Hoặc đường dẫn tuyệt đối đến font của bạn, ví dụ: "C:/Windows/Fonts/Arial.ttf"

    # --- 1. Gọi Gemini API để trích xuất thông tin ---
    thong_tin_cccd_tu_api = trich_xuat_thong_tin_cccd_tu_api(duong_dan_anh_cccd_cua_ban)

    if thong_tin_cccd_tu_api:
        print("\nThông tin CCCD đã trích xuất:")
        for k, v in thong_tin_cccd_tu_api.items():
            print(f"- {k}: {v}")

        # --- 2. Định nghĩa các tọa độ X, Y và kích thước chữ (size) cho từng trường ---
        # **PHẦN NÀY BẠN CẦN ĐIỀU CHỈNH CHÍNH XÁC TÙY VÀO MẪU HỢP ĐỒNG CỦA BẠN**
        # (X, Y) là tọa độ góc trên bên trái của văn bản.
        # Sử dụng một công cụ chỉnh sửa ảnh để lấy tọa độ trên ảnh `hop_dong.png`
        toa_do_va_kich_thuoc_tren_hop_dong = {
            'ho_ten': {'xy': (245, 279), 'size': 16},
            #'que_quan': {'xy': (250, 235), 'size': 16}, # Có thể tách que_quan và noi_cu_tru nếu form hợp đồng có
            #'ngay_sinh': {'xy': (250, 270), 'size': 16},
            'so_cccd': {'xy': (245, 320), 'size': 16},
            'ngay_cap': {'xy': (500, 330), 'size': 16},
            'noi_cap': {'xy': (245, 350), 'size': 16}, # Giả sử nơi cấp nằm bên cạnh ngày cấp
            'noi_cu_tru': {'xy': (245, 300), 'size': 16},
            #'dia_chi_lien_he': {'xy': (250, 410), 'size': 16} # Giả sử có trường địa chỉ liên hệ riêng
        }

        # --- 3. Điền thông tin vào hợp đồng và lưu ảnh ---
        dien_thong_tin_vao_hop_dong(
            duong_dan_hop_dong_goc=duong_dan_hop_dong_goc_cua_ban,
            thong_tin_cccd=thong_tin_cccd_tu_api,
            toa_do_va_kich_thuoc=toa_do_va_kich_thuoc_tren_hop_dong,
            duong_dan_font=duong_dan_font_cua_ban,
            kich_thuoc_mac_dinh_font=24,
            mau_chu=(0, 0, 0),
            duong_dan_hop_dong_moi="hop_dong_da_dien_thong_tin_hoan_thanh.png"
        )
    else:
        print("Không thể trích xuất thông tin từ CCCD, không thể điền vào hợp đồng.")