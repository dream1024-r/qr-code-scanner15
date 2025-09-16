import streamlit as st
import cv2
import numpy as np
from PIL import Image
from datetime import datetime
import requests
import pandas as pd

st.set_page_config(page_title="QR Code 防詐騙掃描器", layout="wide")
st.title("QR Code 防詐騙掃描器（安全版）")

# ==== Safe Browsing 判定 ====
def check_safe_browsing(url: str) -> str:
    api_key = "YOUR_GOOGLE_API_KEY"  # 改成你的 API Key
    endpoint = f"https://safebrowsing.googleapis.com/v4/threatMatches:find?key={api_key}"
    payload = {
        "client": {"clientId": "qr-scanner", "clientVersion": "1.0"},
        "threatInfo": {
            "threatTypes": ["MALWARE","SOCIAL_ENGINEERING","UNWANTED_SOFTWARE"],
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url}]
        }
    }
    try:
        resp = requests.post(endpoint, json=payload, timeout=5)
        data = resp.json()
        return "已知詐騙" if "matches" in data else "安全"
    except:
        return "API 錯誤"

# ==== Session 狀態 ====
if "history" not in st.session_state:
    st.session_state.history = []

blacklist = ["bit.ly","free","login","bank","password","update","verify"]

# ==== QR Code 偵測函式（多 QR） ====
def decode_qr_opencv_multi(pil_image):
    qr_decoder = cv2.QRCodeDetector()
    img = np.array(pil_image.convert("RGB"))
    retval, decoded_info, points, _ = qr_decoder.detectAndDecodeMulti(img)
    if retval:
        return [d for d in decoded_info if d]
    else:
        data, _, _ = qr_decoder.detectAndDecode(img)
        return [data] if data else []

# ==== 圖片掃描 ====
st.subheader("上傳 QR Code 圖片掃描")
uploaded_image = st.file_uploader("上傳圖片檔 (PNG / JPG / JPEG)", type=["png","jpg","jpeg"])
if uploaded_image:
    image = Image.open(uploaded_image)
    decoded_list = decode_qr_opencv_multi(image)
    if decoded_list:
        for qr_text in decoded_list:
            status = "安全"
            if any(k in qr_text.lower() for k in blacklist):
                status = "疑似詐騙"
            else:
                status = check_safe_browsing(qr_text)
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            if not any(h["qr"] == qr_text for h in st.session_state.history):
                st.session_state.history.append({"qr": qr_text, "status": status, "time": timestamp})
            if status in ["已知詐騙","疑似詐騙"]:
                st.warning(f"⚠️ 掃描到 {status} QR Code: {qr_text}")
        st.success("圖片掃描完成")
    else:
        st.warning("未偵測到 QR Code")

# ==== 即時攝像頭掃描（使用官方 st.camera_input） ====
st.subheader("即時攝像頭掃描 QR Code")
camera_image = st.camera_input("請將 QR Code 放入鏡頭畫面")

if camera_image:
    pil_img = Image.open(camera_image)
    decoded_list = decode_qr_opencv_multi(pil_img)
    if decoded_list:
        for qr_text in decoded_list:
            status = "安全"
            if any(k in qr_text.lower() for k in blacklist):
                status = "疑似詐騙"
            else:
                status = check_safe_browsing(qr_text)
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            if not any(h["qr"] == qr_text for h in st.session_state.history):
                st.session_state.history.append({"qr": qr_text, "status": status, "time": timestamp})
            if status in ["已知詐騙","疑似詐騙"]:
                st.warning(f"⚠️ 掃描到 {status} QR Code: {qr_text}")
        st.success("攝像頭掃描完成")
    else:
        st.info("未偵測到 QR Code")

# ==== 歷史紀錄列表 & CSV下載 ====
if st.session_state.history:
    st.subheader("掃描歷史列表")
    df_hist = pd.DataFrame(st.session_state.history)
    st.dataframe(df_hist)
    csv_bytes = df_hist.to_csv(index=False).encode("utf-8-sig")
    st.download_button("下載歷史紀錄 CSV", csv_bytes, "qr_history.csv")
