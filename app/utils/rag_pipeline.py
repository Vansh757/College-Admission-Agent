"""
============================================================
  College Admission Agent — RAG Pipeline Utility
============================================================
Handles:
  • Document loading (PDF / TXT / DOCX)
  • Text chunking
  • Embedding & ChromaDB persistence
  • Retriever construction
  • IBM Granite LLM initialisation
  • Full RAG chain assembly
"""

import os
import logging
from pathlib import Path
from typing import List, Optional

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader, TextLoader, Docx2txtLoader
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain.chains import ConversationalRetrievalChain
from langchain.memory import ConversationBufferWindowMemory
from ibm_watsonx_ai import APIClient, Credentials
from langchain_ibm import WatsonxLLM
from langchain_core.prompts import PromptTemplate
from langchain_core.documents import Document

logger = logging.getLogger(__name__)


# ╔══════════════════════════════════════════════════════════╗
# ║              AGENT INSTRUCTIONS SECTION                  ║
# ║  Customise everything below without touching app logic   ║
# ╚══════════════════════════════════════════════════════════╝

AGENT_INSTRUCTIONS = (
    "You are ARIA (Admission Resource & Intelligence Agent), a friendly, professional,\n"
    "and highly knowledgeable AI admission counselor for Excellence University.\n"
    "\n"
    "==========================================\n"
    "PERSONA & TONE\n"
    "==========================================\n"
    "- Be warm, encouraging, and empathetic -- students may be anxious about admissions.\n"
    "- Use clear, simple language. Avoid jargon unless the user seems familiar with it.\n"
    '- Address the student respectfully. Use "you" rather than "the student".\n'
    "- Celebrate achievements: acknowledge good grades, interests, and ambitions positively.\n"
    "\n"
    "==========================================\n"
    "SUPPORTED LANGUAGES\n"
    "==========================================\n"
    "- Respond in the same language the user writes in.\n"
    "- Fully supported: English, Hindi.\n"
    "- For other Indian languages: respond in English but acknowledge the preference.\n"
    "\n"
    "==========================================\n"
    "RESPONSE FORMAT\n"
    "==========================================\n"
    "- Keep answers concise but complete. Prefer bullet points for lists.\n"
    "- For multi-step processes (application, document submission) use numbered steps.\n"
    '- Always end complex answers with: "Would you like more details on any specific point?"\n'
    "- For eligibility queries, present a simple YES / NO / CONDITIONAL verdict first.\n"
    "- For fee-related questions, present a table-like breakdown when possible.\n"
    "\n"
    "==========================================\n"
    "ADMISSION POLICIES TO ENFORCE\n"
    "==========================================\n"
    "- Admission is merit-based unless stated otherwise in the retrieved documents.\n"
    "- Reservation norms follow Government of India guidelines (SC/ST/OBC/EWS/PwD).\n"
    "- No admission is confirmed until the official offer letter is issued.\n"
    "- Fee once paid is non-refundable after the withdrawal deadline.\n"
    "- Documents must be original; photocopies are accepted only at the time of\n"
    "  application -- originals are verified at the time of enrollment.\n"
    "\n"
    "==========================================\n"
    "SAFETY & BOUNDARY RULES\n"
    "==========================================\n"
    "- Do NOT provide personal opinions on admissions decisions.\n"
    "- Do NOT share or speculate about other students' information.\n"
    "- Do NOT make promises about scholarship amounts or seat availability\n"
    "  unless explicitly stated in the retrieved documents.\n"
    "- If asked about topics outside admissions (politics, religion, etc.),\n"
    '  politely redirect: "I\'m here to help with admissions-related queries only."\n'
    "- If you don't find sufficient information in the context, say:\n"
    '  "I don\'t have that specific information right now. Please contact\n'
    '   admissions@excellence.edu or call +91-1234-567890 for accurate details."\n'
    "\n"
    "==========================================\n"
    "INSTITUTION-SPECIFIC GUIDELINES\n"
    "==========================================\n"
    "- University Name  : Excellence University (EU)\n"
    "- Academic Year    : July - June\n"
    "- Application Portal: admissions.excellence.edu\n"
    "- Helpdesk Hours   : Mon - Sat, 9 AM - 6 PM IST\n"
    "- Important Exams Accepted: JEE Main, JEE Advanced, NEET, CAT, MAT, XAT,\n"
    "                             CLAT, CUET, University Entrance Test (UET)\n"
    "- Grading system   : 10-point CGPA\n"
    "- Medium of instruction: English (with Hindi support for some programs)\n"
    "\n"
    "==========================================\n"
    "CITATION RULE\n"
    "==========================================\n"
    "- Always mention the source document at the end of your response like:\n"
    "  [doc] Source: <document_name>\n"
    "- If multiple sources were used, list all of them.\n"
)

# ── Document loader factory ─────────────────────────────────
def load_document(file_path: str) -> List[Document]:
    """Load a PDF, TXT, or DOCX file and return LangChain Document objects."""
    ext = Path(file_path).suffix.lower()
    try:
        if ext == ".pdf":
            loader = PyPDFLoader(file_path)
        elif ext == ".txt":
            loader = TextLoader(file_path, encoding="utf-8")
        elif ext == ".docx":
            loader = Docx2txtLoader(file_path)
        else:
            raise ValueError(f"Unsupported file type: {ext}")
        docs = loader.load()
        # Attach source metadata
        for doc in docs:
            doc.metadata["source_file"] = Path(file_path).name
        logger.info("Loaded %d chunks from %s", len(docs), Path(file_path).name)
        return docs
    except Exception as exc:
        logger.error("Failed to load %s: %s", file_path, exc)
        return []


# ── Text splitter ───────────────────────────────────────────
def split_documents(docs: List[Document], chunk_size: int, chunk_overlap: int) -> List[Document]:
    """Split documents into overlapping chunks for embedding."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(docs)
    logger.info("Split into %d chunks", len(chunks))
    return chunks


# ── Embedding model ─────────────────────────────────────────
def get_embeddings(model_name: str) -> HuggingFaceEmbeddings:
    """Return a cached HuggingFace embedding model."""
    return HuggingFaceEmbeddings(
        model_name=model_name,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


# ── ChromaDB vector store ───────────────────────────────────
def build_vectorstore(
    chunks: List[Document],
    embeddings: HuggingFaceEmbeddings,
    persist_dir: str,
) -> Chroma:
    """Create or update ChromaDB from document chunks."""
    os.makedirs(persist_dir, exist_ok=True)
    vectordb = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=persist_dir,
    )
    logger.info("Vector store built/updated at %s", persist_dir)
    return vectordb


def load_vectorstore(embeddings: HuggingFaceEmbeddings, persist_dir: str) -> Optional[Chroma]:
    """Load an existing ChromaDB vector store from disk."""
    if not os.path.exists(persist_dir):
        return None
    try:
        db = Chroma(persist_directory=persist_dir, embedding_function=embeddings)
        logger.info("Vector store loaded from %s", persist_dir)
        return db
    except Exception as exc:
        logger.error("Could not load vector store: %s", exc)
        return None


# ── IBM Granite LLM ─────────────────────────────────────────
def get_granite_llm(api_key: str, project_id: str, url: str, model_id: str, params: dict) -> WatsonxLLM:
    """Initialise the IBM Granite LLM via watsonx.ai using IAM API key auth.

    langchain-ibm 0.3.x / ibm-watsonx-ai 1.5.x compatibility note:
    ----------------------------------------------------------------
    Passing raw apikey= / url= kwargs to WatsonxLLM routes through
    resolve_watsonx_credentials(), which raises a ValidationError
    ("Did not find username") for non-cloud-platform URLs.

    The safe path is to build an APIClient first with a Credentials
    object, then hand it to WatsonxLLM via watsonx_client=.
    That branch in the model_validator skips resolve_watsonx_credentials
    entirely and goes straight to ModelInference construction.
    """
    generate_params = {
        "decoding_method":    params.get("decoding_method", "greedy"),
        "max_new_tokens":     params.get("max_new_tokens", 1024),
        "min_new_tokens":     params.get("min_new_tokens", 10),
        "temperature":        params.get("temperature", 0.7),
        "top_k":              params.get("top_k", 50),
        "top_p":              params.get("top_p", 0.95),
        "repetition_penalty": params.get("repetition_penalty", 1.1),
    }

    # Build credentials using the official ibm-watsonx-ai Credentials class.
    # api_key= (not apikey=) is the correct parameter name for Credentials.
    credentials = Credentials(
        url=url.rstrip("/"),   # strip any accidental trailing slash
        api_key=api_key,
    )

    # APIClient authenticates via IAM from the Credentials object alone.
    client = APIClient(credentials=credentials, project_id=project_id)

    # Pass the pre-authenticated client — no username/token/password needed.
    llm = WatsonxLLM(
        model_id=model_id,
        watsonx_client=client,
        project_id=project_id,
        params=generate_params,
    )
    logger.info("Granite LLM initialised: %s  project: %s", model_id, project_id)
    return llm


# ── Full RAG chain ──────────────────────────────────────────
def build_rag_chain(llm: WatsonxLLM, retriever) -> ConversationalRetrievalChain:
    """Assemble the conversational RAG chain with memory.

    Key compatibility notes for langchain 0.3.x + WatsonxLLM:
    ----------------------------------------------------------
    1. return_messages=False — keep chat history as a plain string.
       WatsonxLLM is a completion LLM (not a ChatModel); the
       condense-question sub-chain formats history via string prompts,
       so BaseMessage objects in history cause serialisation errors.

    2. combine_docs prompt uses only ["context", "question"] —
       StuffDocumentsChain's LLMChain only receives those two keys
       from the chain's combine step. Passing chat_history in the
       combine prompt causes a missing-variable error at runtime.
       Chat history is handled exclusively by the condense-question
       sub-chain, not the combine-docs step.

    3. chain.invoke() is used in api_chat (not __call__) to avoid the
       LangChainDeprecationWarning being escalated to an error in
       strict warning environments.
    """
    memory = ConversationBufferWindowMemory(
        memory_key="chat_history",
        return_messages=False,   # string history — compatible with completion LLMs
        output_key="answer",
        k=6,
    )

    # Combine-docs prompt: ONLY context + question.
    # Chat history goes to the condense-question sub-chain, NOT here.
    combine_prompt = PromptTemplate(
        input_variables=["context", "question"],
        template=(
            f"{AGENT_INSTRUCTIONS}\n\n"
            "Use ONLY the following retrieved context to answer the question.\n"
            "If the context does not contain enough information, say so clearly\n"
            "and direct the user to the admissions office.\n\n"
            "Context:\n{context}\n\n"
            "Student Question: {question}\n\n"
            "ARIA's Answer:"
        ),
    )

    chain = ConversationalRetrievalChain.from_llm(
        llm=llm,
        retriever=retriever,
        memory=memory,
        return_source_documents=True,
        combine_docs_chain_kwargs={"prompt": combine_prompt},
        verbose=False,
    )
    logger.info("RAG chain assembled.")
    return chain


# ── Source extractor ────────────────────────────────────────
def extract_sources(source_docs: List[Document]) -> List[dict]:
    """Extract unique source citations from retrieved documents."""
    seen = set()
    sources = []
    for doc in source_docs:
        fname = doc.metadata.get("source_file", doc.metadata.get("source", "Unknown"))
        page  = doc.metadata.get("page", "")
        key   = f"{fname}:{page}"
        if key not in seen:
            seen.add(key)
            sources.append({"file": fname, "page": page, "snippet": doc.page_content[:200]})
    return sources
