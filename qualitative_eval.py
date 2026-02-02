import streamlit as st
import pandas as pd
import os
from datetime import datetime

# 데이터 저장 파일명
DATA_FILE = "qualitative_assessment.csv"

# ==============================================================================
# 1. 평가 기준 및 라벨 정의 (근거: 정성평가 양식.pdf)
# ==============================================================================

# 3가지 사업 유형 정의
PROJECT_TYPES = [
    "공공시설 및 기타 부문",
    "어항·항만 부문",
    "중간재가공공장용지 부문"
]

# 평가 항목별 5점 척도 라벨 정의
# (주의: 갈등, 환경영향, 재해위험은 1점이 부정적(높음), 5점이 긍정적(낮음/부재)인 역척도임)
CRITERIA_CONFIG = {
    "입지타당성": ["① 매우 낮음", "② 낮음", "③ 보통", "④ 높음", "⑤ 매우 높음"],
    "매립예정지 안전성": ["① 매우 낮음", "② 낮음", "③ 보통", "④ 높음", "⑤ 매우 높음"],
    "매립으로 인한 갈등": ["① 갈등 높음", "② 갈등 존재", "③ 보통", "④ 갈등 낮음", "⑤ 갈등 부재"],
    "매립에 따른 환경영향": ["① 매우 높음", "② 높음", "③ 보통", "④ 낮음", "⑤ 매우 낮음"],
    "월파·침수 등 재해위험": ["① 매우 높음", "② 높음", "③ 보통", "④ 낮음", "⑤ 매우 낮음"],
    "매립목적 적합성": ["① 매우 낮음", "② 낮음", "③ 보통", "④ 높음", "⑤ 매우 높음"],
    "임해입지 적합도": ["① 매우 낮음", "② 낮음", "③ 보통", "④ 높음", "⑤ 매우 높음"],
    "매립지 규모 적절성": ["① 매우 낮음", "② 낮음", "③ 보통", "④ 높음", "⑤ 매우 높음"],
    "경제성": ["① 매우 낮음", "② 낮음", "③ 보통", "④ 높음", "⑤ 매우 높음"],
    "사업의 효과": ["① 매우 낮음", "② 낮음", "③ 보통", "④ 높음", "⑤ 매우 높음"]
}

def load_data():
    """CSV 파일에서 데이터를 불러오거나 없으면 빈 DataFrame 생성"""
    if os.path.exists(DATA_FILE):
        try:
            return pd.read_csv(DATA_FILE)
        except Exception:
            return pd.DataFrame() # 파일이 깨졌을 경우 빈 DF 반환
    else:
        # 초기 컬럼 설정
        columns = ["사용자", "사업명", "유형", "작성일시"] + list(CRITERIA_CONFIG.keys()) + \
                  ["종합의견_분야", "주변여건", "중점검토", "반영조건"]
        return pd.DataFrame(columns=columns)

def save_data(df):
    """데이터를 CSV 파일로 저장"""
    df.to_csv(DATA_FILE, index=False, encoding='utf-8-sig')

# ==============================================================================
# 2. 메인 애플리케이션
# ==============================================================================
def main():
    st.set_page_config(page_title="공유수면 매립 정성평가", layout="wide")
    
    st.title("📝 제4차 공유수면매립기본계획 정성평가 시스템")
    st.markdown("본 시스템은 **'정성평가 양식.pdf'**에 근거하여 전문가 현장평가 결과를 수집합니다.")

    # --- [사이드바] 로그인 및 사용자 설정 ---
    with st.sidebar:
        st.header("사용자 접속")
        user_id = st.text_input("평가자 성명 (ID)", placeholder="예: 홍길동")
        
        # 관리자 모드 확인 (예: 'admin' 또는 '연구책임자' 입력 시)
        is_admin = False
        if user_id in ["admin", "연구책임자"]:
            is_admin = True
            st.success("👑 관리자(연구책임자) 모드")
        
        st.divider()
        st.info("※ 본인 이름으로 입력한 내용만 수정 가능하며, 다른 평가자의 내용은 조회할 수 없습니다.")

    # 로그인이 안 된 경우 중단
    if not user_id:
        st.warning("👈 왼쪽 사이드바에서 성명을 입력해주세요.")
        return

    # 데이터 로드
    df = load_data()

    # 탭 구성: 평가 입력 vs 결과 확인
    tab1, tab2 = st.tabs(["✍️ 정성평가 입력", "📊 종합 결과 분석 (관리자 전용)"])

    # --------------------------------------------------------------------------
    # [Tab 1] 정성평가 입력 (평가자용)
    # --------------------------------------------------------------------------
    with tab1:
        st.subheader(f"[{user_id}] 위원님 평가 작성")
        
        col1, col2 = st.columns(2)
        with col1:
            project_name = st.text_input("지구명 (사업명)", placeholder="예: 월포항 지구")
        with col2:
            p_type = st.selectbox("평가 부문 유형", PROJECT_TYPES)

        if project_name:
            # 기존 입력값 필터링 (본인, 해당 사업, 해당 유형)
            user_data = df[(df['사용자'] == user_id) & (df['사업명'] == project_name) & (df['유형'] == p_type)]
            
            # -----------------------------------------------------------
            # [입력 폼 시작]
            # -----------------------------------------------------------
            with st.form("qualitative_form"):
                st.markdown("### 1. 지표별 5점 척도 평가")
                st.caption("※ 정성평가 양식 기준: ①(1점)~⑤(5점). 점수가 높을수록 타당성이 높음.")
                
                scores = {}
                # 10개 평가항목 루프
                for metric, labels in CRITERIA_CONFIG.items():
                    # 기본값 설정 (3점 = 인덱스 2)
                    default_idx = 2
                    
                    # [오류 해결 로직] 기존 데이터가 있으면 안전하게 불러와서 인덱스로 변환
                    if not user_data.empty:
                        try:
                            # 데이터가 있으면 값을 가져옴 (iloc은 필터링된 첫 번째 행)
                            saved_val = user_data.iloc[metric]
                            # 숫자로 변환 (실수형 문자열 처리 포함)
                            val = int(float(saved_val))
                            # 1~5 범위 체크 (범위를 벗어나면 기본값 2 사용)
                            if 1 <= val <= 5:
                                default_idx = val - 1
                            else:
                                default_idx = 2
                        except (ValueError, TypeError, IndexError, KeyError):
                            # 데이터가 비어있거나 깨져있으면 기본값 사용
                            default_idx = 2
                    
                    # 라디오 버튼 생성
                    st.write(f"**{metric}**")
                    selected_label = st.radio(
                        label=f"{metric} 선택",
                        options=labels,  # 라벨 리스트 (①~⑤)
                        index=default_idx,
                        horizontal=True,
                        label_visibility="collapsed",
                        key=f"radio_{metric}"
                    )
                    
                    # 선택된 라벨에서 점수 추출 ("① ..." -> 1)
                    # 라벨 리스트에서의 인덱스 + 1이 점수가 됨
                    score_val = labels.index(selected_label) + 1
                    scores[metric] = score_val
                    st.divider()

                st.markdown("### 2. 전문가 종합 평가 의견")
                
                # 기존 텍스트 데이터 로드 (안전하게 처리)
                def_field = "해양공학"
                def_cond = ""
                def_point = ""
                def_ref = ""
                
                if not user_data.empty:
                    try:
                        def_field = user_data.iloc['종합의견_분야'] if pd.notna(user_data.iloc['종합의견_분야']) else "해양공학"
                        def_cond = user_data.iloc['주변여건'] if pd.notna(user_data.iloc['주변여건']) else ""
                        def_point = user_data.iloc['중점검토'] if pd.notna(user_data.iloc['중점검토']) else ""
                        def_ref = user_data.iloc['반영조건'] if pd.notna(user_data.iloc['반영조건']) else ""
                    except Exception:
                        pass # 로드 실패시 기본값 유지

                # 분야 선택 리스트
                field_options = ["해양공학", "환경", "공간계획", "경제산업"]
                # 기존 값이 리스트에 없으면 기본값으로 대체
                field_index = field_options.index(def_field) if def_field in field_options else 0

                field = st.selectbox("전문 분야", field_options, index=field_index)
                
                txt_cond = st.text_area("주변 여건 및 현황", value=def_cond, height=100, 
                                        help="핵심 현황, 필요성, 불가피성 등")
                txt_point = st.text_area("중점 검토 사항", value=def_point, height=100,
                                         help="사업의 예상 문제점, 해소 방안 등")
                txt_ref = st.text_area("반영할 경우 조건", value=def_ref, height=100,
                                       help="사업내용 또는 방법 조정, 면적 축소 등")

                # [중요] submit_button은 반드시 form 블록 안쪽, 마지막에 위치
                submitted = st.form_submit_button("평가 저장하기")

            # -----------------------------------------------------------
            # [제출 후 처리]
            # -----------------------------------------------------------
            if submitted:
                new_record = {
                    "사용자": user_id,
                    "사업명": project_name,
                    "유형": p_type,
                    "작성일시": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "종합의견_분야": field,
                    "주변여건": txt_cond,
                    "중점검토": txt_point,
                    "반영조건": txt_ref
                }
                # 점수 데이터 병합
                new_record.update(scores)
                
                # 기존 데이터프레임에서 현재 사용자의 해당 사업 데이터를 제외 (수정 처리를 위해 삭제)
                # 조건: 사용자, 사업명, 유형이 모두 일치하는 행 제거
                if not df.empty:
                    df = df[~((df['사용자'] == user_id) & (df['사업명'] == project_name) & (df['유형'] == p_type))]
                
                # 새 데이터 추가
                new_df = pd.DataFrame([new_record])
                df = pd.concat([df, new_df], ignore_index=True)
                
                # 저장
                save_data(df)
                st.success("✅ 평가 내용이 성공적으로 저장되었습니다.")
                # 화면 갱신을 위해 rerun (선택 사항)
                # st.experimental_rerun() 

    # --------------------------------------------------------------------------
    # [Tab 2] 결과 취합 (연구책임자용)
    # --------------------------------------------------------------------------
    with tab2:
        if not is_admin:
            st.error("🚫 이 탭은 연구책임자(관리자)만 접근할 수 있습니다.")
        else:
            st.subheader("📊 전체 평가 결과 집계")
            
            # 사업명 선택 (데이터가 있을 경우에만)
            all_projects = []
            if not df.empty and '사업명' in df.columns:
                all_projects = df['사업명'].unique()
            
            target_project = st.selectbox("집계할 사업명 선택", all_projects)
            
            if target_project:
                proj_df = df[df['사업명'] == target_project]
                st.info(f"선택한 사업: **{target_project}** (총 {len(proj_df)}명 평가 참여)")
                
                # 1. 정량적 수치 집계 (총점 및 평균)
                st.markdown("#### 1. 평가 척도(5점 만점) 집계")
                score_cols = list(CRITERIA_CONFIG.keys())
                
                # 데이터가 있고 숫자 컬럼이 존재하는지 확인
                if not proj_df.empty:
                    # 점수 컬럼만 추출하여 숫자로 변환 (오류 방지)
                    num_df = proj_df[score_cols].apply(pd.to_numeric, errors='coerce')
                    
                    # 통계 계산
                    stats_df = num_df.agg(['mean', 'sum']).transpose()
                    stats_df.columns = ['평균 점수', '총점']
                    stats_df['평균 점수'] = stats_df['평균 점수'].round(2)
                    
                    col_a, col_b = st.columns([1, 2])
                    with col_a:
                        st.dataframe(stats_df.style.highlight_max(axis=0))
                    with col_b:
                        st.bar_chart(stats_df['평균 점수'])
                else:
                    st.write("데이터가 없습니다.")

                # 2. 정성적 의견 그룹화
                st.markdown("#### 2. 전문가 의견 취합 (작성자별)")
                
                opinion_categories = {
                    "주변여건": "주변 여건 및 현황",
                    "중점검토": "중점 검토 사항",
                    "반영조건": "반영할 경우 조건"
                }
                
                for col_key, col_name in opinion_categories.items():
                    with st.expander(f"📌 {col_name} 모아보기", expanded=True):
                        for idx, row in proj_df.iterrows():
                            # 작성자가 입력한 내용이 있을 경우에만 표시
                            if pd.notna(row[col_key]) and str(row[col_key]).strip() != "":
                                st.markdown(f"**[{row['사용자']} / {row['종합의견_분야']}]**")
                                st.text(row[col_key])
                                st.markdown("---")

                # 3. 엑셀 다운로드
                st.markdown("#### 3. 결과 파일 다운로드")
                csv_data = proj_df.to_csv(index=False, encoding='utf-8-sig')
                st.download_button(
                    label="📥 전체 결과 엑셀(CSV) 다운로드",
                    data=csv_data,
                    file_name=f"{target_project}_정성평가결과.csv",
                    mime="text/csv"
                )

if __name__ == "__main__":
    main()