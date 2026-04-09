import streamlit as st
import os
from core_engine import process_paper
from database import init_db, save_to_error_book, get_all_errors
import plotly.express as px

# 1. 初始化配置
st.set_page_config(page_title="Agent Harness 2.0", layout="wide")
init_db()

# 确保临时文件夹存在
if not os.path.exists("temp"):
    os.makedirs("temp")

# 2. 侧边栏导航控制
st.sidebar.title("🎓 智能学习中心")
menu = st.sidebar.radio("跳转至", ["📝 考卷批改", "📚 复习错题本", "📊 学情报告"])

# --- 逻辑 A: 考卷批改 (核心批改功能) ---
if menu == "📝 考卷批改":
    st.header("📝 智能批改助手 (DeepSeek 增强版)")
    uploaded_file = st.file_uploader("请上传试卷照片 (JPG/PNG)", type=['jpg', 'jpeg', 'png'])

    if uploaded_file:
        # 保存文件，使用英文名规避编码错误
        file_path = os.path.join("temp", "current_task.jpg")
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

        col1, col2 = st.columns([1, 1])
        with col1:
            st.image(uploaded_file, caption="待批改原图", use_container_width=True)

        # 点击开始批改
        if st.button("🚀 开始深度分析", type="primary"):
            with st.spinner("AI 老师正在认真阅卷，请稍候..."):
                try:
                    results = process_paper(file_path)
                    st.session_state['results'] = results
                except Exception as e:
                    st.error(f"批改过程中出现问题: {str(e)}")

        # 显示批改结果
        if 'results' in st.session_state:
            with col2:
                st.subheader("批改明细")
                for i, item in enumerate(st.session_state['results']):
                    status_color = "green" if item['status'] == "正确" else "red"
                    emoji = "✅" if item['status'] == "正确" else "❌"
                    
                    with st.expander(f"{emoji} 题号 {item['no']} | {item['kp']} | :{status_color}[{item['status']}]"):
                        st.markdown(f"**题目:** {item['content']}")
                        st.markdown(f"**你的答案:** `{item['user_ans']}`")
                        st.markdown(f"**AI 解析:** {item['analysis']}")
                        st.info(f"💡 老师评语: {item['comment']}")
                        
                        # 错题一键收藏
                        if item['status'] == "错误":
                            if st.button(f"📥 存入错题本", key=f"save_btn_{i}"):
                                save_to_error_book(item['content'], item['user_ans'], item['analysis'], item['kp'])
                                st.toast(f"第 {item['no']} 题已同步至错题本！")

# --- 逻辑 B: 复习错题本 (卡片美化版) ---
elif menu == "📚 复习错题本":
    st.header("📓 精选错题集")
    df = get_all_errors()
    
    if df.empty:
        st.info("你的错题本还是空的，快去练习吧！")
    else:
        # 搜索与过滤工具栏
        c1, c2 = st.columns([2, 1])
        with c1:
            search_query = st.text_input("🔍 搜索题目关键字...", placeholder="输入题目中的文字...")
        with c2:
            tag_list = ["全部"] + list(df['kp'].unique())
            tag_filter = st.selectbox("🎯 知识点筛选", tag_list)
        
        # 执行过滤
        display_df = df.copy()
        if search_query:
            display_df = display_df[display_df['question'].str.contains(search_query, na=False)]
        if tag_filter != "全部":
            display_df = display_df[display_df['kp'] == tag_filter]

        # 卡片流渲染
        for index, row in display_df.iterrows():
            st.markdown(f"""
            <div style="border:1px solid #e6e9ef; border-radius:12px; padding:20px; margin-bottom:20px; background-color:white; box-shadow: 0 4px 6px rgba(0,0,0,0.05);">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <span style="background-color:#ffecec; color:#ff4b4b; padding:4px 12px; border-radius:20px; font-size:12px; font-weight:bold;">{row['kp']}</span>
                    <span style="color:#a0a0a0; font-size:12px;">📅 {row['date']}</span>
                </div>
                <div style="margin-top:15px; font-size:16px; font-weight:500; color:#1f2937;">
                    {row['question']}
                </div>
                <div style="margin-top:10px; padding:10px; background-color:#fff5f5; border-radius:8px; border-left:4px solid #ff4b4b;">
                    <small style="color:#6b7280;">我的错误答案：</small><br>
                    <b style="color:#dc2626;">{row['user_answer']}</b>
                </div>
                <details style="margin-top:15px; cursor:pointer;">
                    <summary style="color:#2563eb; font-weight:500;">查看 AI 深度解析</summary>
                    <div style="margin-top:10px; padding:15px; background-color:#f9fafb; border-radius:8px; font-size:14px; color:#4b5563; line-height:1.6;">
                        {row['analysis']}
                    </div>
                </details>
            </div>
            """, unsafe_allow_html=True)

# --- 逻辑 C: 学情报告 (图文并茂) ---
elif menu == "📊 学情报告":
    st.header("📊 个人学情诊断报告")
    df = get_all_errors()
    
    if df.empty:
        st.warning("暂无足够数据生成报告。")
    else:
        # 核心指标看板
        total = len(df)
        most_common_kp = df['kp'].mode()[0] if not df['kp'].empty else "N/A"
        
        k1, k2, k3 = st.columns(3)
        k1.metric("已录入错题", f"{total} 道")
        k2.metric("最需关注知识点", most_common_kp)
        k3.metric("复习建议指数", "⭐⭐⭐⭐", delta="需尽快复习")

        st.markdown("---")
        
        c_left, c_right = st.columns([1.5, 1])
        
        with c_left:
            # 数据统计：确保 Y 轴是整数
            kp_counts = df['kp'].value_counts().reset_index()
            kp_counts.columns = ['知识点', '错误次数']
            
            fig = px.bar(kp_counts, x='知识点', y='错误次数', 
                         text_auto='.0f', # 强制显示整数标签
                         color='错误次数', color_continuous_scale='Bluered_r',
                         title="薄弱知识点统计 (次数必须为整数)")
            
            # 彻底解决 0.5 次这种显示 Bug
            fig.update_yaxes(dtick=1) 
            st.plotly_chart(fig, use_container_width=True)

        with c_right:
            st.markdown("### 🤖 AI 助教建议")
            st.success(f"**当前状态**：你已经完成了 {total} 道题目的整理，习惯很棒！")
            st.error(f"**警报**：知识点 **{most_common_kp}** 错误频率最高，建议重读教材相关章节。")
            st.info("**学习建议**：下周三前，请点击左侧'复习错题本'，将筛选出的题目重新做一遍。")
            
            # 展示鼓励图片
            st.image("https://img.freepik.com/free-vector/students-watching-webinar-computer-studying-online_74855-15522.jpg", caption="坚持就是胜利！")