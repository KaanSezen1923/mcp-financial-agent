import streamlit as st 
import requests 

API_URL = "http://localhost:8000/api/analyze"

user_query=st.chat_input("Hisse Sembolü Giriniz (örn: ASELS)")

if user_query:
    with st.spinner("Analiz yapılıyor..."):
        response = requests.post(API_URL, json={"symbol": user_query})
        if response.status_code == 200:
            data = response.json()
            st.write(data["prediction"])
        else:
            st.error("Hata: " + response.text)