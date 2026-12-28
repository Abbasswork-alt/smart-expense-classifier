import sys
from pathlib import Path
import streamlit as st
import csv
import pandas as pd

PROJECT_PATH = Path(__file__).resolve().parents[1]
if str(PROJECT_PATH) not in sys.path:
    sys.path.insert(0, str(PROJECT_PATH))
from src.predict import UnrecognizedDescription
from src.language_predict import explain_language
from src.unified_review import read_csv, classify_csv, review, serving_threshold

st.set_page_config(page_title='Violet | Expense Classifier', page_icon='🟣', layout='wide')
EXAMPLES = [
    'Carrefour groceries', 'Starbucks coffee', 'McDonalds lunch',
    'Whole Foods groceries', 'Uber ride to airport', 'Shell fuel payment',
    'Delta Air Lines ticket', 'Water utility payment', 'Internet bill Comcast',
    'Netflix monthly payment', 'Spotify subscription', 'Disney+ subscription',
    'Amazon headphones purchase', 'Walmart household shopping',
    'Target clothing purchase', 'Dental clinic appointment', 'Doctor medical visit',
    'Monthly rent payment', 'Microsoft 365 subscription', 'Hilton hotel booking',
]

def reset_page():
    for key in ("last_result", "description", "example_choice"):
        st.session_state.pop(key, None)


pages = {"Unified": "unified", "English": "english", "العربية": "arabic", "Arabic + English": "mixed"}
st.sidebar.title("Violet")
page = st.sidebar.radio("Classifier", list(pages), on_change=reset_page)
language = pages[page]
if language == "unified":
    EXAMPLES = ["paid the electricity bill", "دفعت فاتورة الإنترنت", "طلبت pizza للبيت"]
elif language == "arabic":
    EXAMPLES = ["دفعت فاتورة الإنترنت", "أجرة سيارة للمطار", "زيارة طبيب الأسنان"]
elif language == "mixed":
    EXAMPLES = ["دفعت internet للبيت", "taxi من المطار", "طلبت pizza للبيت"]

st.markdown('''
<style>
[data-testid="stAppViewContainer"] {background:#fcfbff; color:#211e33;}
.block-container {max-width:1100px; padding-top:3.5rem;}
[data-testid="stSidebar"] {background:white; border-right:1px solid #e9e7f0;}
[data-testid="stSidebar"] h1 {color:#6a42dc;}
[data-testid="stHeader"] {background:transparent;}
h1,h2,h3 {letter-spacing:-.035em;}
.hero h1 {font-size:clamp(2.2rem,4vw,3.55rem); line-height:1.08; letter-spacing:-.055em;}
.hero span {color:#6a42dc;}
.hero p {color:#534f65; font-size:1rem;}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius:18px;}
div.stButton > button[kind="primary"] {
    background:#7147e5; color:white; border:0; border-radius:12px; padding:.7rem 1.2rem;
}
div.stButton > button[kind="primary"]:hover {background:#5e35d4; color:white;}
@media (prefers-reduced-motion:no-preference) {
    @keyframes welcome {from {transform:translateY(9px); opacity:0;}}
    @keyframes float {50% {transform:translateY(-5px) rotate(-2deg);}}
    .hero,[data-testid="stMetric"] {animation:welcome .35s ease-out;}
    [data-testid="stImage"] {animation:float 5s ease-in-out infinite;}
    div.stButton > button {transition:transform .2s,background .2s;}
    div.stButton > button:hover {transform:translateY(-2px);}
}
@media (max-width:640px) {
    [data-testid="stImage"] {display:none;}
}
</style>
''', unsafe_allow_html=True)

intro, art = st.columns([2, 1], vertical_alignment="center")
with intro:
    st.markdown("""
<div class="hero">
  <h1>Where does this<br><span>expense belong?</span></h1>
  <p>Enter a purchase to see its category and the words behind the prediction.</p>
</div>
""", unsafe_allow_html=True)
with art:
    st.image(str(PROJECT_PATH / "app/violet_v3_web/receipt.webp"), width=240)

with st.sidebar:
    st.header('Expense categories')
    st.write('Food · Transport · Bills · Shopping · Health · Entertainment · Other')
    st.divider()
    st.subheader('How to try it')
    st.write('1. Choose an example or write your own.\n\n2. Click Classify expense.\n\n3. Review the category and confidence.')
    st.caption('Each description receives one category. Use separate descriptions for separate purchases.')

def clear_result():
    st.session_state.pop('last_result', None)

def choose_example():
    if st.session_state.example_choice:
        st.session_state.description = st.session_state.example_choice
        clear_result()

left, right = st.columns([1.4,1], gap='large')
with left:
    st.subheader('Your expense')
    st.selectbox(f'Try one of {len(EXAMPLES)} examples', [''] + EXAMPLES,
        format_func=lambda value: value or 'Choose an example…',
        key='example_choice', on_change=choose_example)
    description = st.text_input('Expense description', placeholder=('English, العربية, or a mix of both' if language == 'unified' else EXAMPLES[0]),
        key='description', on_change=clear_result)
    if st.button('Classify expense', type='primary', use_container_width=True):
        if not description.strip():
            clear_result()
            st.warning('Needs review · Blank description' if language == 'unified' else 'Enter a description first.')
        else:
            try:
                with st.spinner('Reading your expense…'):
                    st.session_state.last_result = explain_language(description, language)
            except UnrecognizedDescription as error:
                clear_result()
                st.warning('Needs review · No recognized words' if language == 'unified' else str(error))
            except FileNotFoundError:
                st.error('The saved model is missing. Restore it in the models folder to continue.')
with right:
    st.subheader('Your prediction')
    with st.container(border=True):
        result = st.session_state.get('last_result')
        if result:
            st.caption('PREDICTED CATEGORY')
            st.subheader(result['category'])
            st.metric('Estimated confidence', f"{result['confidence']:.1%}")
            st.progress(float(result['confidence']))
            if language == 'unified':
                status, reason = review(result['confidence'], serving_threshold())
                st.write(status + (' · ' + reason if reason else ''))
            st.caption('Confidence is an estimate, not a guarantee.')
            if "features" in result:
                st.markdown("**Why this category?**")
                features = result["features"]
                if features:
                    st.caption("Words and phrases that supported this category, strongest first")
                    for item in features:
                        st.text(item["feature"])
                else:
                    st.caption("No whole word or phrase had a positive contribution.")
            else:
                st.caption("Click Classify expense again to see the supporting words.")
        else:
            st.info('Your result will appear here. Choose an example or enter your own expense.')
st.divider()
if language == 'unified':
    st.subheader("Classify a CSV")
    upload = st.file_uploader("Upload a UTF-8 CSV", type=["csv"])
    if upload is not None:
        try:
            header, rows = read_csv(upload.getvalue())
            column = st.selectbox("Description column", range(len(header)),
                                  format_func=lambda i: f"{i + 1}. {header[i]}")
            batch_key = (upload.file_id, column)
            if st.button("Classify CSV"):
                st.session_state.batch_result = (batch_key, classify_csv(header, rows, column))
            saved = st.session_state.get("batch_result")
            if saved and saved[0] == batch_key:
                payload, names, preview = saved[1]
                st.caption(f"{len(rows):,} rows classified · previewing the first {len(preview)}")
                # Display positional headers so duplicate input names also work.
                st.dataframe(pd.DataFrame(preview, columns=[f"{i+1}. {n}" for i,n in enumerate(names)]))
                st.download_button("Download classified CSV", payload, "classified.csv", "text/csv")
        except (UnicodeError, csv.Error, ValueError) as error:
            st.error(f"Could not read CSV: {error}")
with st.expander('About this demo & its limitations'):
    if language == "unified":
        st.write("One model uses word and character patterns to classify English, Arabic, and mixed descriptions.")
    else:
        st.write('English expense notes combine a multilingual sentence encoder with the bank classifier. Arabic uses word and character features. Mixed descriptions use logistic regression.')
    st.write('Unfamiliar merchants, real descriptions, and combined purchases may be misclassified, even at high confidence. Other includes expenses outside the six specific categories.')
