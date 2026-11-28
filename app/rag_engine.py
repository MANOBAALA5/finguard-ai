import chromadb
from google import genai
from app.config import settings

client = genai.Client(api_key=settings.GEMINI_API_KEY)

COMPLIANCE_POLICIES = [
    "Policy RBI-2024-01 (High-Value Out-of-Pattern Transfer): Any single transaction exceeding INR 40,000 that is more than 5x the customer's 30-day average spend must be held for step-up authentication or temporary freeze.",
    "Policy RBI-2024-02 (Velocity & Card Testing Attack): Three or more transactions executed within a 10-minute window on the same account indicate automated card testing or account takeover; immediate freeze and dispute initiation required.",
    "Policy RBI-2024-03 (Unrecognized Device & Geo-Anomaly): High-value payments initiated from a new device ID outside the customer's registered home city carry elevated account-takeover risk and require mandatory OTP challenge or account freeze.",
    "Policy VISA-CB-10.4 (Card-Not-Present Fraud Liability): Under network chargeback rules, merchants and issuers must block suspected unauthorized e-commerce or international wire transactions before settlement to prevent non-recoverable chargeback losses.",
    "Policy AML-2025-07 (Legitimate VIP & Travel Exception): If a high-value transaction occurs on the customer's known registered device within their home city at a verified Tier-1 merchant, classify as LOW/MEDIUM risk and recommend APPROVE or CHALLENGE_OTP rather than freezing.",
]


def _embed_text(text: str) -> list[float]:
    res = client.models.embed_content(model=settings.EMBED_MODEL, contents=text)
    return res.embeddings[0].values


def get_compliance_collection():
    chroma_client = chromadb.PersistentClient(path=str(settings.CHROMA_DIR))
    collection = chroma_client.get_or_create_collection(
        name="finguard_compliance_policies",
        metadata={"hnsw:space": "cosine"},
    )

    if collection.count() == 0:
        embeddings = [_embed_text(policy) for policy in COMPLIANCE_POLICIES]
        collection.add(
            ids=[f"pol_{i}" for i in range(len(COMPLIANCE_POLICIES))],
            documents=COMPLIANCE_POLICIES,
            embeddings=embeddings,
        )
    return collection


def search_compliance_rules(query: str, top_k: int = 2) -> list[dict]:
    """Retrieves the most relevant RBI, AML, or chargeback compliance rules for a fraud scenario."""
    collection = get_compliance_collection()
    query_vec = _embed_text(query)
    results = collection.query(query_embeddings=[query_vec], n_results=top_k)

    matches = []
    for doc, dist in zip(results["documents"][0], results["distances"][0]):
        matches.append({"policy_text": doc, "similarity_score": round(1 - dist, 4)})
    return matches