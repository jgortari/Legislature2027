import os,hmac
import streamlit as st
import pandas as pd
from openai import OpenAI
from engine import sessions,bills,analyze
st.set_page_config(page_title='Reno Legislative Bill Finder',page_icon='🏛️',layout='wide')
def secret(name,default=''):
    try: return os.getenv(name) or st.secrets.get(name,default)
    except FileNotFoundError: return os.getenv(name,default)
password=secret('APP_PASSWORD')
if not password:
    st.error('Administrator: configure APP_PASSWORD in server secrets before use.'); st.stop()
if not st.session_state.get('authorized'):
    with st.form('login'):
        entered=st.text_input('Access password',type='password'); submit=st.form_submit_button('Sign in')
    if submit and hmac.compare_digest(entered.encode(),password.encode()): st.session_state.authorized=True; st.rerun()
    st.stop()
st.title('Reno Legislative Bill Finder')
st.caption('Open States / Plural • Municipal policy screening • Not an official City position')
key=secret('OPENSTATES_API_KEY'); ai=secret('OPENAI_API_KEY'); model=secret('OPENAI_MODEL','gpt-4.1-mini')
if not key or not ai: st.error('Administrator: configure both API keys in server secrets.'); st.stop()
@st.cache_data(ttl=3600,show_spinner=False)
def load_sessions(_key): return sessions(_key)
@st.cache_data(ttl=3600,show_spinner=False)
def load_bills(_key,session): return bills(_key,session)
with st.sidebar:
    year=st.radio('Regular session',[2027,2025]); refresh=st.button('Refresh legislative data')
    if refresh: load_sessions.clear(); load_bills.clear(); st.session_state.pop('report',None)
    st.caption('Data cached for one hour. Each analysis uses paid AI requests.')
try:
    available=load_sessions(key)
    choices=[s for s in available if str(year) in (str(s.get('name',''))+' '+str(s.get('start_date',''))+' '+str(s.get('identifier',''))) and 'special' not in str(s.get('name','')).lower() and s.get('classification')!='special']
    if not choices: st.warning(f'Open States does not currently list a matching {year} regular session. Try 2025.'); st.stop()
    selected=st.selectbox('Open States session',[s['identifier'] for s in choices],format_func=lambda x:next(s.get('name',x) for s in choices if s['identifier']==x))
    with st.spinner('Retrieving legislative inventory…'): inventory=load_bills(key,selected)
except Exception as e:
    st.error(f'Unable to load legislative inventory: {type(e).__name__}')
    if isinstance(e, RuntimeError) and str(e).startswith('Open States request failed: '):
        st.error(str(e))
    elif isinstance(e, KeyError):
        st.error(f'Missing API field: {e.args[0]}')
    st.stop()
st.metric('Available legislative measures',len(inventory))
if not inventory: st.info('No measures returned by Open States for this session.'); st.stop()
examples=['Identify all bills that could directly or indirectly impact the City of Reno.','Identify bills that could reduce municipal revenues.','Find potential new funding sources for local governments.','Identify unfunded mandates and public safety costs.','Find bills affecting property tax, C-Tax and redevelopment.']
example=st.selectbox('Suggested research prompt',examples)
prompt=st.text_area('Research question',example,max_chars=4000,key='prompt_'+str(examples.index(example)))
st.info('Screens every retrieved measure using title, subjects and available abstracts, not full statutory text. Missing abstracts and uncertain applicability require manual review.')
if st.button('Find relevant bills',type='primary',disabled=not prompt.strip()):
    st.session_state.pop('report',None); rows=[]; failed=[]; progress=st.progress(0); client=OpenAI(api_key=ai,timeout=90,max_retries=2)
    for i in range(0,len(inventory),15):
        batch=inventory[i:i+15]
        try: rows.extend(analyze(client,model,prompt,batch))
        except Exception: failed.extend(b['id'] for b in batch)
        progress.progress(min(1,(i+len(batch))/len(inventory)))
    lookup={b['id']:b for b in inventory}; output=[]
    for r in rows:
        b=lookup[r['id']]; sources=b.get('sources') or []; output.append({'Bill':b['identifier'],'Title':b['title'],'Relevance':r['relevance'],'Potential impact':r.get('impact',''),'Direction':r.get('direction',''),'Department':r.get('department',''),'Uncertainty':r.get('uncertainty',''),'Latest action':b.get('latest_action_description',''),'Action date':b.get('latest_action_date',''),'Source':sources[0].get('url','') if sources else b.get('openstates_url',''),'Open States':b.get('openstates_url','')})
    st.session_state.report=(selected,prompt,output,failed,len(inventory))
report=st.session_state.get('report')
if report and report[0]==selected:
    _,question,output,failed,total=report
    st.subheader('Screening results'); st.write(question); st.caption(f'{len(output)} of {total} measures screened; {len(failed)} failed.')
    if failed: st.warning('Incomplete screening. Failed measures: '+', '.join(b['identifier'] for b in inventory if b['id'] in failed))
    if output:
        df=pd.DataFrame(output); levels=st.multiselect('Relevance filter',['High','Medium','Low','Unclear','None'],default=['High','Medium','Low','Unclear']); view=df[df.Relevance.isin(levels)].copy(); view['_rank']=view.Relevance.map({'High':0,'Medium':1,'Unclear':2,'Low':3,'None':4}); view=view.sort_values('_rank').drop(columns='_rank')
        st.dataframe(view,hide_index=True,use_container_width=True,column_config={'Source':st.column_config.LinkColumn(),'Open States':st.column_config.LinkColumn()})
        def safe(v): return "'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@','\t','\r')) else v
        st.download_button('Export all screened measures (CSV)',df.map(safe).to_csv(index=False).encode('utf-8-sig'),'reno-bills.csv','text/csv')
with st.expander('Browse all retrieved bills'):
    st.dataframe(pd.DataFrame([{'Bill':b['identifier'],'Title':b['title'],'Source':b.get('openstates_url','')} for b in inventory]),hide_index=True,column_config={'Source':st.column_config.LinkColumn()})
