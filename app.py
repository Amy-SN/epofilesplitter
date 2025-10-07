import streamlit as st
from PyPDF2 import PdfReader, PdfWriter
import re
import zipfile
import io

st.set_page_config(page_title="EPO PDF Splitter", page_icon="📄")

st.title("📄 EPO PDF Document Splitter")
st.write("Upload a combined EPO PDF and split it into individual documents based on bookmarks")

uploaded_file = st.file_uploader("Choose a PDF file", type="pdf")

if uploaded_file is not None:
    pdf_reader = PdfReader(uploaded_file)
    
    st.success(f"✓ PDF loaded: {len(pdf_reader.pages)} pages")
    
    outline = pdf_reader.outline
    documents = []
    
    # Extract documents
    for item in outline:
        if isinstance(item, list):
            for sub_item in item:
                if not isinstance(sub_item, list):
                    try:
                        title = sub_item.title if hasattr(sub_item, 'title') else "Unknown"
                        page = pdf_reader.get_destination_page_number(sub_item)
                        if not title.isdigit():
                            documents.append({'title': title, 'page': page})
                    except:
                        pass
        else:
            try:
                title = item.title if hasattr(item, 'title') else "Unknown"
                page = pdf_reader.get_destination_page_number(item)
                if not title.isdigit():
                    documents.append({'title': title, 'page': page})
            except:
                pass
    
    # Remove duplicates
    seen_pages = set()
    unique_docs = []
    for doc in documents:
        if doc['page'] not in seen_pages:
            seen_pages.add(doc['page'])
            unique_docs.append(doc)
    
    documents = sorted(unique_docs, key=lambda x: x['page'])
    
    st.info(f"Found {len(documents)} bookmarks")
    
    # Skip first document option
    skip_first = st.checkbox("Skip first document (patent title page)", value=True)
    
    if skip_first and len(documents) > 0:
        st.caption(f"Skipping: '{documents[0]['title']}'")
        documents = documents[1:]
    
    st.write(f"**Will create {len(documents)} separate PDFs**")
    
    # Preview
    with st.expander("📋 Preview document list"):
        for i, doc in enumerate(documents[:20]):
            st.text(f"{i + 1}. {doc['title'][:80]}")
        if len(documents) > 20:
            st.text(f"... and {len(documents) - 20} more")
    
    if st.button("🚀 Split PDF", type="primary"):
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        def format_title(title):
            date_match = re.match(r'(\d{2})/(\d{2})/(\d{4})\s+(.*)', title)
            if date_match:
                day, month, year, rest = date_match.groups()
                return f"{year}-{month}-{day} {rest}"
            return title
        
        zip_buffer = io.BytesIO()
        
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for i, doc in enumerate(documents):
                status_text.text(f"Processing document {i + 1} of {len(documents)}...")
                progress_bar.progress((i + 1) / len(documents))
                
                start_page = doc['page']
                end_page = documents[i + 1]['page'] if i < len(documents) - 1 else len(pdf_reader.pages)
                
                pdf_writer = PdfWriter()
                for page_num in range(start_page, end_page):
                    pdf_writer.add_page(pdf_reader.pages[page_num])
                
                formatted_title = format_title(doc['title'])
                safe_title = "".join(c for c in formatted_title if c.isalnum() or c in (' ', '-', '_')).strip()[:100]
                filename = f"{i + 1:04d}_{safe_title}.pdf"
                
                pdf_buffer = io.BytesIO()
                pdf_writer.write(pdf_buffer)
                pdf_buffer.seek(0)
                zip_file.writestr(filename, pdf_buffer.read())
        
        zip_buffer.seek(0)
        status_text.empty()
        progress_bar.empty()
        
        st.success(f"✅ Successfully split into {len(documents)} documents!")
        
        st.download_button(
            label="📥 Download All Documents (ZIP)",
            data=zip_buffer,
            file_name="epo_split_documents.zip",
            mime="application/zip",
            type="primary"
        )

st.markdown("---")
st.caption("Made for splitting EPO patent register PDFs")
