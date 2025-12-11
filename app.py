import streamlit as st
import random
import datetime
import smtplib
from email.mime.text import MIMEText
from email.header import Header

# ================= 配置区域 =================
PASSING_SCORE = 80
QUESTIONS_PER_ROUND = 20
TARGET_EMAIL = "manager@capellahotel.com"  # 接收结果的管理员邮箱

# 题库 (这里为了演示只放了部分，请您将之前的20多道题完整放入)
QUESTION_BANK = [
    {"q": "公司差旅费管理的模式是什么？", "options": ["A. 实报实销制", "B. 事前申请和事后报销监督相结合", "C. 全额包干制"], "ans": "B"},
    {"q": "出差申请单需通过什么方式提交？", "options": ["A. 纸质单据", "B. 口头汇报", "C. 企业微信打卡"], "ans": "C"},
    {"q": "A类地区包括哪些城市？", "options": ["A. 北上广深", "B. 仅北京上海", "C. 省会城市"], "ans": "A"},
    # ... 请在此处补充完整题库 ...
]

def send_email(history):
    """发送邮件逻辑 (使用云端密钥)"""
    # 从 Streamlit Secrets 读取敏感信息
    smtp_server = st.secrets["email"]["smtp_server"]
    smtp_port = st.secrets["email"]["smtp_port"]
    email_user = st.secrets["email"]["email_user"]
    email_pass = st.secrets["email"]["email_pass"]

    text_content = f"【差旅制度考核报告】\n提交时间：{datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n"
    text_content += f"最终结果：{'✅ 通过' if history[-1]['score'] >= PASSING_SCORE else '❌ 未通过'}\n"
    text_content += f"总尝试次数：{len(history)} 次\n\n详细记录：\n"
    
    for idx, record in enumerate(history, 1):
        status = "通过" if record['score'] >= PASSING_SCORE else "未通过"
        text_content += f"第{idx}次: {record['score']}分 ({status}) | 耗时: {record['duration']}秒\n"
    
    msg = MIMEText(text_content, 'plain', 'utf-8')
    msg['From'] = email_user
    msg['To'] = TARGET_EMAIL
    msg['Subject'] = Header(f"考核结果通知 - {datetime.datetime.now().strftime('%m-%d')}", 'utf-8')
    
    try:
        server = smtplib.SMTP_SSL(smtp_server, smtp_port)
        server.login(email_user, email_pass)
        server.sendmail(email_user, TARGET_EMAIL, msg.as_string())
        server.quit()
        return True
    except Exception as e:
        st.error(f"邮件发送失败: {e}")
        return False

def main():
    st.set_page_config(page_title="差旅费制度考核", page_icon="📝")
    st.title("📝 RG-JPL002 差旅费报销制度考核")

    if 'history' not in st.session_state:
        st.session_state.history = []
    if 'current_questions' not in st.session_state:
        st.session_state.current_questions = random.sample(QUESTION_BANK, min(len(QUESTION_BANK), QUESTIONS_PER_ROUND))
        st.session_state.start_time = datetime.datetime.now()
    if 'exam_finished' not in st.session_state:
        st.session_state.exam_finished = False

    # 考试界面
    if not st.session_state.exam_finished:
        st.info(f"📋 共 {QUESTIONS_PER_ROUND} 题，满分100分，{PASSING_SCORE}分及格。")
        with st.form("exam_form"):
            answers = {}
            for idx, item in enumerate(st.session_state.current_questions, 1):
                st.write(f"**{idx}. {item['q']}**")
                answers[idx] = st.radio(f"q_{idx}", item['options'], key=f"q_{idx}", label_visibility="collapsed")
                st.write("---")
            
            submitted = st.form_submit_button("提交试卷")
        
        if submitted:
            score = 0
            correct_count = 0
            for idx, item in enumerate(st.session_state.current_questions, 1):
                user_choice = answers[idx].split(".")[0]
                if user_choice == item['ans']:
                    correct_count += 1
            
            final_score = int(correct_count * (100 / QUESTIONS_PER_ROUND))
            duration = (datetime.datetime.now() - st.session_state.start_time).seconds
            
            st.session_state.history.append({"score": final_score, "duration": duration})
            st.session_state.exam_finished = True
            st.rerun()

    # 结果界面
    else:
        last_attempt = st.session_state.history[-1]
        st.metric("本次得分", f"{last_attempt['score']}分")
        
        if last_attempt['score'] >= PASSING_SCORE:
            st.success("🎉 恭喜！您已通过考核！")
            with st.spinner("正在发送成绩单给管理员..."):
                if send_email(st.session_state.history):
                    st.toast("邮件发送成功！")
            st.balloons()
        else:
            st.error(f"⚠️ 未达到 {PASSING_SCORE} 分，请重试。")
            st.write("**历史成绩记录：**")
            st.table(st.session_state.history)
            
            if st.button("🔄 重新开始 (换一批题目)"):
                st.session_state.current_questions = random.sample(QUESTION_BANK, min(len(QUESTION_BANK), QUESTIONS_PER_ROUND))
                st.session_state.start_time = datetime.datetime.now()
                st.session_state.exam_finished = False
                st.rerun()

if __name__ == "__main__":
    main()