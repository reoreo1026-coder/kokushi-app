import pandas as pd
import streamlit as st
import random
import os
import re
from datetime import datetime

st.set_page_config(page_title="国試五択アプリ", layout="centered")

# =====================
# CSV読み込み
# =====================
df = pd.read_csv("questions.csv", encoding="utf-8-sig")
df.columns = df.columns.str.strip()

df.columns = ["回", "番号", "問題文", "選択肢1", "選択肢2", "選択肢3", "選択肢4", "選択肢5", "答え", "解説"]

# =====================
# session_state初期化
# =====================
defaults = {
    "username": None,
    "history": [],
    "wrong_list": [],
    "total": 0,
    "correct_count": 0,
    "answered": False,
    "last_answer": None,
    "last_confidence": None,
    "question_set": None,
    "q_index": 0
}

for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

st.session_state.total = int(st.session_state.total)
st.session_state.correct_count = int(st.session_state.correct_count)

# =====================
# 名前入力
# =====================
if st.session_state.username is None:
    st.title("国試五択アプリ")

    name = st.text_input("名前（ひらがな）")

    if st.button("開始"):
        name = name.strip()

        if not re.fullmatch(r"[ぁ-んー]+", name):
            st.error("ひらがなのみで入力して")
        else:
            st.session_state.username = name
            st.rerun()

    st.stop()

# =====================
# 問題セット
# =====================
if st.session_state.question_set is None:
    idxs = list(range(len(df)))
    random.shuffle(idxs)
    st.session_state.question_set = idxs[:20]
    st.session_state.q_index = 0

def next_q():
    st.session_state.q_index += 1
    st.session_state.answered = False
    st.session_state.last_answer = None
    st.session_state.last_confidence = None

# =====================
# スコア
# =====================
st.sidebar.header("スコア")
st.sidebar.write(f"名前：{st.session_state.username}")
st.sidebar.write(f"解答数：{st.session_state.total}")
st.sidebar.write(f"正解数：{st.session_state.correct_count}")

rate = 0 if st.session_state.total == 0 else (
    st.session_state.correct_count / st.session_state.total * 100
)
st.sidebar.write(f"正答率：{rate:.1f}%")

# =====================
# 管理者画面
# =====================
st.sidebar.markdown("---")
st.sidebar.subheader("管理者")

admin_pw = st.sidebar.text_input("パスワード", type="password")

if admin_pw == "admin123":

    st.title("🔐 管理者ダッシュボード")

    tab1, tab2, tab3 = st.tabs(["問題一覧", "ユーザー分析", "履歴"])

    with tab1:
        st.dataframe(df)

    with tab2:
        if os.path.exists("user_history.csv"):
            admin_df = pd.read_csv("user_history.csv")

            admin_df["正解フラグ"] = admin_df["正誤"].apply(
                lambda x: 1 if str(x).strip() == "正解" else 0
            )

            stats = admin_df.groupby("名前").agg(
                使用回数=("正誤", "count"),
                正解数=("正解フラグ", "sum"),
            )

            stats["正答率"] = (stats["正解数"] / stats["使用回数"] * 100).round(1)

            st.dataframe(stats.sort_values("正答率", ascending=False))
        else:
            st.warning("履歴なし")

    with tab3:
        if os.path.exists("user_history.csv"):
            st.dataframe(pd.read_csv("user_history.csv"))
        else:
            st.warning("履歴なし")

    st.stop()

# =====================
# 20問終了チェック
# =====================
if st.session_state.q_index >= 20:
    st.title("お疲れ様でした！")
    st.write(f"正解数：{st.session_state.correct_count} / 20")
    rate = st.session_state.correct_count / 20 * 100
    st.write(f"正答率：{rate:.1f}%")
    if st.button("もう一度"):
        st.session_state.question_set = None
        st.session_state.q_index = 0
        st.session_state.total = 0
        st.session_state.correct_count = 0
        st.session_state.answered = False
        st.session_state.last_answer = None
        st.session_state.last_confidence = None
        st.session_state.history = []
        st.rerun()
    st.stop()

# =====================
# 問題表示
# =====================
idx = st.session_state.question_set[st.session_state.q_index]
q = df.iloc[idx]

st.subheader(f"{st.session_state.q_index + 1} / 20")
st.write(q["問題文"])

choices = [
    f"① {q['選択肢1']}",
    f"② {q['選択肢2']}",
    f"③ {q['選択肢3']}",
    f"④ {q['選択肢4']}",
    f"⑤ {q['選択肢5']}"
]

user_answer = st.radio("答え", choices, key=f"a{idx}")

confidence = st.selectbox(
    "自信度",
    [
        "1：自信なし",
        "2：あまり自信なし",
        "3：どちらとも言えない",
        "4：やや自信あり",
        "5：自信あり"
    ],
    key=f"c{idx}"
)

# =====================
# 答え合わせ
# =====================
if not st.session_state.answered:

    if st.button("答え合わせ"):

        correct_num = int(str(q["答え"]).strip())
        correct_text = choices[correct_num - 1]

        is_correct = (user_answer == correct_text)

        st.session_state.total += 1
        if is_correct:
            st.session_state.correct_count += 1
        else:
            if idx not in st.session_state.wrong_list:
                st.session_state.wrong_list.append(idx)

        record = {
            "日時": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "名前": st.session_state.username,
            "問題文": q["問題文"],
            "自分の答え": user_answer,
            "正解": correct_text,
            "正誤": "正解" if is_correct else "不正解",
            "自信度": confidence
        }

        st.session_state.history.append(record)

        save_df = pd.DataFrame([record])
        if os.path.exists("user_history.csv"):
            save_df.to_csv(
                "user_history.csv",
                mode="a",
                header=False,
                index=False,
                encoding="utf-8-sig"
            )
        else:
            save_df.to_csv(
                "user_history.csv",
                index=False,
                encoding="utf-8-sig"
            )

        st.session_state.last_answer = user_answer
        st.session_state.last_confidence = confidence
        st.session_state.answered = True

        st.rerun()

# =====================
# 結果表示
# =====================
if st.session_state.answered:

    correct_num = int(str(q["答え"]).strip())
    correct_text = choices[correct_num - 1]

    if st.session_state.last_answer == correct_text:
        st.success("正解！")
    else:
        st.error(f"不正解。正解は {correct_text}")

    st.write(f"自信度：{st.session_state.last_confidence}")

    # 解説表示
    if pd.notna(q["解説"]) and str(q["解説"]).strip() != "":
        st.info(f"📝 解説：{q['解説']}")

    if st.button("次へ"):
        next_q()
        st.rerun()

# =====================
# 履歴
# =====================
st.markdown("---")

with st.expander("履歴"):
    if st.session_state.history:
        st.dataframe(pd.DataFrame(st.session_state.history))
    else:
        st.write("なし")