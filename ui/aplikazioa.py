import streamlit as st

from assistant.kontsulta_sortzailea import sortu_kontsulta
from assistant.balidatzailea import balidatu, aldaketa_da, BalidazioErrorea
from assistant.exekutatzailea import aurreikusi, exekutatu, ExekuzioErrorea
from assistant.promptak import erantzun_mezuak
from assistant.llm_bezeroa import chat
from assistant.erregistroa import erregistratu

st.title("Euskotren laguntzailea")

# baieztapenaren zain dagoen aldaketa
if "zain" not in st.session_state:
    st.session_state.zain = None

galdera = st.chat_input("Idatzi zure galdera")

if galdera:
    st.session_state.zain = None
    st.write("**Galdera:**", galdera)

    try:
        eragiketa = balidatu(sortu_kontsulta(galdera))
    except (BalidazioErrorea, ValueError) as e:
        erregistratu(galdera, errorea=str(e))
        st.error(e)
        st.stop()

    if eragiketa["operazioa"] == "ez_dagokio":
        erregistratu(galdera, eragiketa)
        st.write(eragiketa["azalpena"])

    elif aldaketa_da(eragiketa):
        st.session_state.zain = (galdera, eragiketa)

    else:
        try:
            emaitza = exekutatu(eragiketa)
        except ExekuzioErrorea as e:
            erregistratu(galdera, eragiketa, errorea=str(e))
            st.error(e)
            st.stop()

        erregistratu(galdera, eragiketa, emaitza)
        st.write(chat(erantzun_mezuak(galdera, emaitza["emaitzak"]), temperature=0.3))

        with st.expander("Kontsulta"):
            st.json(eragiketa)
            st.write("Emaitzak:", emaitza["emaitzak"])

if st.session_state.zain:
    galdera, eragiketa = st.session_state.zain
    info = aurreikusi(eragiketa)
    st.warning(f"{info['azalpena']} ({info['kopurua']} dokumentu). Baieztatu?")

    bai, ez = st.columns(2)
    if bai.button("Bai"):
        emaitza = exekutatu(eragiketa)
        erregistratu(galdera, eragiketa, emaitza, baieztatua=True)
        st.success(f"Eginda: {emaitza['kopurua']} dokumentu.")
        st.session_state.zain = None
    if ez.button("Ez"):
        erregistratu(galdera, eragiketa, baieztatua=False)
        st.info("Ezeztatuta.")
        st.session_state.zain = None