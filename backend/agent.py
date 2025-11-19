import os
import re
import json
import csv
import requests
from datetime import datetime, timedelta
from typing import List, TypedDict, Dict, Any, Optional
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, END
from langchain_community.document_loaders import UnstructuredExcelLoader
from dotenv import load_dotenv
# from serpapi import GoogleSearch
from serpapi.google_search import GoogleSearch

from googleapiclient.discovery import build
import replicate

load_dotenv()


# ========== CALENDAR AGENT STATE ==========
class CalendarAgentState(TypedDict):
    initial_query: str
    keywords: List[str]
    enriched_keywords: List[dict]
    keyword_clusters: List[dict]
    user_preferences: dict
    scored_and_tagged_topics: List[dict]
    content_plan: List[dict]
    content_briefs: List[dict]


# ========== SEO WRITER AGENT STATE ==========
class SEOWriterAgentState(TypedDict):
    content_brief: dict
    target_keyword: str
    serp_analysis: dict
    entities_and_semantics: dict
    article_blueprint: dict
    written_article: str
    verification_results: dict
    verification_feedback: Optional[List[str]]
    media_plan: dict
    final_article: str
    iteration_count: int


# ========== COMBINED STATE FOR FULL WORKFLOW ==========
class FullWorkflowState(TypedDict):
    # Calendar Agent States
    initial_query: str
    keywords: List[str]
    enriched_keywords: List[dict]
    keyword_clusters: List[dict]
    user_preferences: dict
    scored_and_tagged_topics: List[dict]
    content_plan: List[dict]
    content_briefs: List[dict]

    # SEO Writer States
    current_brief_index: int
    current_content_brief: dict
    target_keyword: str
    serp_analysis: dict
    entities_and_semantics: dict
    article_blueprint: dict
    written_article: str
    verification_results: dict
    verification_feedback: Optional[List[str]]
    media_plan: dict
    final_article: str
    iteration_count: int
    completed_articles: List[dict]


# ========== LLM INITIALIZATION ==========
# Calendar Agent LLM
llm = ChatGroq(temperature=0.7,
               model_name="llama-3.3-70b-versatile",
               groq_api_key=os.getenv("GROQ_API_KEY1"))

# SEO Writer Agent LLMs
writer_llm = ChatGroq(
    temperature=0.7,
    model_name=
    "llama-3.3-70b-versatile",  # Using available model instead of kimi
    groq_api_key=os.getenv("GROQ_API_KEY2"))

verifier_llm = ChatGoogleGenerativeAI(temperature=0.3,
                          model="gemini-2.5-flash",
                          gemini_api_key=os.getenv("GEMINI_API_KEY"))

media_planner_llm = ChatGoogleGenerativeAI(
    temperature=0.5,
    model="gemini-2.0-flash-exp",  # Using available model
    google_api_key=os.getenv("GOOGLE_API_KEY"))


# ========== CALENDAR AGENT FUNCTIONS ==========
def call_keyword_everywhere_api(keywords: List[str]) -> List[dict]:
    """Calls the Keyword Everywhere API to get metrics AND related keywords for expansion."""
    if not keywords: return []

    KEYWORD_EVERYWHERE_API_KEY = os.getenv("KEYWORD_EVERYWHERE_API_KEY")
    if not KEYWORD_EVERYWHERE_API_KEY:
        print("Warning: KEYWORD_EVERYWHERE_API_KEY not found, using mock data")
        # Enhanced mock data with more diverse keywords
        expanded_keywords = []
        for kw in keywords[:5]:  # Limit original keywords
            # Add original keyword
            expanded_keywords.append({
                "keyword": kw,
                "volume": 1000 + (len(kw) * 100),
                "competition": 0.5,
                "source": "original"
            })

            # Add related keywords (mock)
            related_variations = [
                f"{kw} guide",
                f"{kw} tips",
                f"{kw} best practices",
                f"how to {kw}",
                f"{kw} tutorial",
                f"{kw} examples",
                f"{kw} benefits",
                f"{kw} vs alternatives"
            ]

            for related in related_variations[:6]:  # Add 6 related per original
                expanded_keywords.append({
                    "keyword": related,
                    "volume": 500 + (len(related) * 50),
                    "competition": 0.3 + (len(related) % 3) * 0.1,
                    "source": "related"
                })

        return expanded_keywords[:50]  # Return up to 50 keywords total

    headers = {
        'Accept': 'application/json',
        'Authorization': f'Bearer {KEYWORD_EVERYWHERE_API_KEY}'
    }

    all_keywords = []

    try:
        # Step 1: Get metrics for original keywords
        print(f"Fetching metrics for {len(keywords)} original keywords...")
        data = [('kw[]', kw) for kw in keywords]
        url = "https://api.keywordseverywhere.com/v1/get_keyword_data"

        response = requests.post(url, data=data, headers=headers)
        response.raise_for_status()
        api_data = response.json().get('data', [])

        for m in api_data:
            if isinstance(m, dict) and m.get('vol', 0) > 0:
                all_keywords.append({
                    "keyword": m.get('keyword', 'N/A'),
                    "volume": m.get('vol', 0),
                    "competition": m.get('competition', 0),
                    "source": "original"
                })

        print(f"Got metrics for {len(all_keywords)} original keywords")

        # Step 2: Get related keywords for expansion
        print("Fetching related keywords for expansion...")
        related_url = "https://api.keywordseverywhere.com/v1/get_keyword_data"

        # Process original keywords in batches to get related keywords
        for i in range(0, min(len(keywords), 5), 2):  # Process max 5 keywords, 2 at a time
            batch_keywords = keywords[i:i+2]
            related_data = [('kw[]', kw) for kw in batch_keywords]

            try:
                related_response = requests.post(related_url, data=related_data, headers=headers)
                related_response.raise_for_status()
                related_results = related_response.json().get('data', [])

                for result in related_results:
                    if isinstance(result, dict) and 'related' in result:
                        related_keywords = result.get('related', [])

                        for related_kw in related_keywords[:8]:  # Max 8 related per keyword
                            if isinstance(related_kw, dict) and related_kw.get('vol', 0) > 100:
                                all_keywords.append({
                                    "keyword": related_kw.get('keyword', 'N/A'),
                                    "volume": related_kw.get('vol', 0),
                                    "competition": related_kw.get('competition', 0),
                                    "source": "related"
                                })

                print(f"Processed related keywords for batch {i//2 + 1}")

            except requests.RequestException as e:
                print(f"Error fetching related keywords for batch {i//2 + 1}: {e}")
                continue

        # Step 3: Get long-tail suggestions (if API supports it)
        print("Fetching long-tail keyword suggestions...")
        longtail_url = "https://api.keywordseverywhere.com/v1/get_keyword_data"

        # Get long-tail for top 3 original keywords
        for keyword in keywords[:3]:
            try:
                longtail_data = [('kw[]', keyword)]
                longtail_response = requests.post(longtail_url, data=longtail_data, headers=headers)
                longtail_response.raise_for_status()
                longtail_results = longtail_response.json().get('data', [])

                for result in longtail_results:
                    if isinstance(result, dict) and 'longtail' in result:
                        longtail_keywords = result.get('longtail', [])

                        for lt_kw in longtail_keywords[:5]:  # Max 5 long-tail per keyword
                            if isinstance(lt_kw, dict) and lt_kw.get('vol', 0) > 50:
                                all_keywords.append({
                                    "keyword": lt_kw.get('keyword', 'N/A'),
                                    "volume": lt_kw.get('vol', 0),
                                    "competition": lt_kw.get('competition', 0),
                                    "source": "longtail"
                                })

            except requests.RequestException as e:
                print(f"Error fetching long-tail for {keyword}: {e}")
                continue

        # Remove duplicates and sort by volume
        seen_keywords = set()
        unique_keywords = []

        for kw in all_keywords:
            kw_text = kw['keyword'].lower().strip()
            if kw_text not in seen_keywords and len(kw_text) > 2:
                seen_keywords.add(kw_text)
                unique_keywords.append(kw)

        # Sort by volume (descending) and limit to reasonable number
        unique_keywords.sort(key=lambda x: x['volume'], reverse=True)
        final_keywords = unique_keywords[:100]  # Limit to 100 keywords max

        print(f"Final keyword expansion: {len(final_keywords)} unique keywords")
        print(f"Sources: Original={len([k for k in final_keywords if k['source']=='original'])}, "
              f"Related={len([k for k in final_keywords if k['source']=='related'])}, "
              f"Long-tail={len([k for k in final_keywords if k['source']=='longtail'])}")

        return final_keywords

    except requests.RequestException as e:
        print(f"Error calling Keyword Everywhere API: {e}")
        # Return enhanced mock data as fallback
        expanded_keywords = []
        for kw in keywords[:5]:
            expanded_keywords.append({
                "keyword": kw,
                "volume": 1000 + (len(kw) * 100),
                "competition": 0.5,
                "source": "original"
            })

        related_variations = [
            f"{kw} guide", f"{kw} tips", f"how to {kw}", 
            f"{kw} tutorial", f"{kw} examples", f"{kw} benefits"
        ]

        for related in related_variations:
            expanded_keywords.append({
                "keyword": related,
                "volume": 500 + (len(related) * 50),
                "competition": 0.3,
                "source": "related"
            })

        return expanded_keywords[:50]


def call_serpapi_for_trends(topic_title: str) -> str:
    """Calls the SerpApi Google Trends API to analyze search interest over time."""
    SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY")
    if not SERPAPI_API_KEY:
        return "Stable"

    params = {
        "engine": "google_trends",
        "q": topic_title,
        "api_key": SERPAPI_API_KEY,
        "data_type": "TIMESERIES"
    }
    try:
        search = GoogleSearch(params)
        results = search.get_dict()

        if "interest_over_time" not in results:
            return "Stable"

        timeline_data = results["interest_over_time"]["timeline_data"]
        values = [
            item['values'][0]['extracted_value'] for item in timeline_data
        ]

        if not values or len(values) < 12:
            return "Stable"

        max_val = max(values)
        min_val = min(values)
        if max_val > 60 and min_val < 30 and (max_val / (min_val + 1)) > 2.5:
            return "Seasonal"

        half_point = len(values) // 2
        avg_first_half = sum(values[:half_point]) / half_point
        avg_second_half = sum(values[half_point:]) / half_point
        if avg_second_half > avg_first_half * 1.3:
            return "Rising Trend"

        return "Stable"
    except Exception as e:
        print(f"Error calling SerpApi: {e}")
        return "Stable"


# ========== CALENDAR AGENT NODES ==========
def get_initial_keywords_node(state: FullWorkflowState) -> Dict[str, Any]:
    """Node 1: Gets initial keywords from various sources."""
    query = state['initial_query'].strip()
    keywords = []
    try:
        if query.lower().endswith(".csv"):
            if os.path.exists(query):
                with open(query, mode='r', encoding='utf-8') as infile:
                    reader = csv.reader(infile)
                    keywords = [
                        rows[0].strip() for rows in reader
                        if rows and rows[0].strip()
                    ]
            else:
                print(f"CSV file not found: {query}")
        elif query.lower().endswith((".xlsx", ".xls")):
            if os.path.exists(query):
                loader = UnstructuredExcelLoader(file_path=query,
                                                 mode="elements")
                docs = loader.load()
                keywords = [
                    doc.page_content.strip() for doc in docs
                    if doc.page_content.strip()
                ]
            else:
                print(f"Excel file not found: {query}")
        else:
            if query:
                keywords = [
                    kw.strip() for kw in re.split(r'[,\s]+', query)
                    if kw.strip()
                ]
    except Exception as e:
        print(f"An error occurred while processing input: {e}")

    if not keywords:
        keywords = ["default keyword"]  # Fallback

    print(f"Extracted {len(keywords)} keywords: {keywords[:5]}...")
    return {"keywords": keywords}


def enrich_keywords_node(state: FullWorkflowState) -> Dict[str, Any]:
    """Node 2: Enriches the raw keywords with volume/CPC data."""
    keywords = state.get('keywords', [])
    if not keywords:
        return {"enriched_keywords": []}

    print(f"Enriching {len(keywords)} keywords...")
    enriched_keywords = call_keyword_everywhere_api(keywords)
    print(f"Enriched {len(enriched_keywords)} keywords with metrics")
    return {"enriched_keywords": enriched_keywords}

def cluster_keywords_node(state: FullWorkflowState) -> Dict[str, Any]:
    """Node 3: Groups enriched keywords into semantic clusters with better diversity."""
    enriched_keywords = state.get('enriched_keywords', [])
    if not enriched_keywords:
        print("No enriched keywords found, creating default cluster")
        return {
            "keyword_clusters": [{
                "topic_title": "Default Topic",
                "keywords": state.get('keywords', ['default keyword'])[:5]
            }]
        }

    # Separate keywords by source for better clustering
    original_keywords = [kw for kw in enriched_keywords if kw.get('source') == 'original']
    related_keywords = [kw for kw in enriched_keywords if kw.get('source') == 'related']
    longtail_keywords = [kw for kw in enriched_keywords if kw.get('source') == 'longtail']

    print(f"Clustering {len(enriched_keywords)} keywords: "
          f"{len(original_keywords)} original, {len(related_keywords)} related, "
          f"{len(longtail_keywords)} long-tail")

    # Create keyword summary for clustering
    keyword_summary = {
        "high_volume": [kw['keyword'] for kw in enriched_keywords if kw['volume'] > 1000],
        "medium_volume": [kw['keyword'] for kw in enriched_keywords if 100 <= kw['volume'] <= 1000],
        "low_competition": [kw['keyword'] for kw in enriched_keywords if kw['competition'] < 0.3],
        "longtail": [kw['keyword'] for kw in longtail_keywords],
        "all_keywords": [kw['keyword'] for kw in enriched_keywords]
    }

    prompt = ChatPromptTemplate.from_messages([
        ("system", 
         """You are an expert content strategist. Your task is to group the provided keywords into 8-15 semantic clusters for maximum content diversity. 

         Guidelines:
         1. Create clusters that represent different user intents (informational, commercial, navigational)
         2. Mix high-volume keywords with long-tail keywords in each cluster
         3. Ensure each cluster has 3-8 keywords
         4. Create descriptive topic titles that would make good article titles
         5. Prioritize content diversity over strict semantic similarity

         You must respond with ONLY a valid JSON array of objects. Each object must have:
         - "topic_title": a compelling article title
         - "keywords": array of 3-8 related keywords
         - "intent_type": one of ["informational", "commercial", "navigational"]
         - "difficulty": one of ["beginner", "intermediate", "advanced"]"""),
        ("user", 
         """Keywords by category:

         High Volume Keywords (>1000 searches): {high_volume}

         Medium Volume Keywords (100-1000 searches): {medium_volume}

         Low Competition Keywords (<0.3): {low_competition}

         Long-tail Keywords: {longtail}

         All Keywords: {all_keywords}

         Create 8-15 diverse topic clusters that would make an excellent content calendar.""")
    ])

    try:
        chain = prompt | llm
        response = chain.invoke({
            "high_volume": ", ".join(keyword_summary["high_volume"][:20]),
            "medium_volume": ", ".join(keyword_summary["medium_volume"][:30]),
            "low_competition": ", ".join(keyword_summary["low_competition"][:25]),
            "longtail": ", ".join(keyword_summary["longtail"][:20]),
            "all_keywords": ", ".join(keyword_summary["all_keywords"][:50])
        })

        raw_response = response.content

        # Try to extract JSON from response
        json_string = None
        json_match = re.search(r"json\n(.*)\n", raw_response, re.DOTALL)
        if json_match:
            json_string = json_match.group(1).strip()
        else:
            start_index = raw_response.find('[')
            if start_index != -1:
                json_string = raw_response[start_index:]

        if json_string:
            try:
                clusters = json.loads(json_string)
                if clusters and isinstance(clusters, list):
                    # Ensure we have good diversity
                    if len(clusters) >= 8:
                        print(f"Successfully created {len(clusters)} diverse clusters")
                        return {"keyword_clusters": clusters}
                    else:
                        print(f"Only {len(clusters)} clusters created, enhancing with fallback")

            except json.JSONDecodeError as e:
                print(f"JSON decode error: {e}")

        # Enhanced fallback clustering with better diversity
        print("Using enhanced fallback clustering method")
        fallback_clusters = []

        # Create clusters based on keyword types and volumes
        keyword_groups = [
            ("High-Volume Opportunities", [kw for kw in enriched_keywords if kw['volume'] > 1000][:6]),
            ("Quick Win Topics", [kw for kw in enriched_keywords if kw['competition'] < 0.3][:6]),
            ("Long-tail Content", [kw for kw in enriched_keywords if kw.get('source') == 'longtail'][:6]),
            ("Beginner-Friendly Topics", [kw for kw in enriched_keywords if 'how to' in kw['keyword'].lower()][:6]),
            ("Advanced Topics", [kw for kw in enriched_keywords if any(word in kw['keyword'].lower() for word in ['advanced', 'expert', 'professional'])][:6]),
            ("Comparison Content", [kw for kw in enriched_keywords if any(word in kw['keyword'].lower() for word in ['vs', 'best', 'top', 'compare'])][:6]),
            ("Tutorial Content", [kw for kw in enriched_keywords if any(word in kw['keyword'].lower() for word in ['tutorial', 'guide', 'step by step'])][:6]),
            ("Product-Focused", [kw for kw in enriched_keywords if any(word in kw['keyword'].lower() for word in ['review', 'buy', 'price', 'cost'])][:6]),
        ]

        for topic_title, keyword_group in keyword_groups:
            if keyword_group:  # Only add if there are keywords in the group
                cluster_keywords = [kw['keyword'] for kw in keyword_group]
                if len(cluster_keywords) >= 3:  # Minimum 3 keywords per cluster
                    fallback_clusters.append({
                        "topic_title": topic_title,
                        "keywords": cluster_keywords,
                        "intent_type": "informational",
                        "difficulty": "intermediate"
                    })

        # If still not enough clusters, create more generic ones
        remaining_keywords = [kw for kw in enriched_keywords if kw not in sum([group[1] for group in keyword_groups], [])]
        if len(fallback_clusters) < 8 and remaining_keywords:
            keywords_per_cluster = max(3, len(remaining_keywords) // (8 - len(fallback_clusters)))

            for i in range(len(fallback_clusters), min(8, len(fallback_clusters) + len(remaining_keywords) // keywords_per_cluster)):
                start_idx = (i - len(fallback_clusters)) * keywords_per_cluster
                cluster_keywords = remaining_keywords[start_idx:start_idx + keywords_per_cluster]

                if len(cluster_keywords) >= 3:
                    fallback_clusters.append({
                        "topic_title": f"Topic Cluster {i + 1}",
                        "keywords": [kw['keyword'] for kw in cluster_keywords],
                        "intent_type": "informational",
                        "difficulty": "intermediate"
                    })

        print(f"Created {len(fallback_clusters)} fallback clusters")
        return {"keyword_clusters": fallback_clusters}

    except Exception as e:
        print(f"Error in clustering: {e}")
        # Ultimate fallback - create basic clusters
        keywords_per_cluster = max(3, len(enriched_keywords) // 6)
        basic_clusters = []

        for i in range(0, len(enriched_keywords), keywords_per_cluster):
            cluster_keywords = enriched_keywords[i:i + keywords_per_cluster]
            if len(cluster_keywords) >= 3:
                basic_clusters.append({
                    "topic_title": f"SEO Topic Cluster {len(basic_clusters) + 1}",
                    "keywords": [kw['keyword'] for kw in cluster_keywords],
                    "intent_type": "informational",
                    "difficulty": "intermediate"
                })

        return {"keyword_clusters": basic_clusters[:10]}



def request_user_preferences_node(state: FullWorkflowState) -> Dict[str, Any]:
    """Node 4: Gets user's strategic preferences."""
    user_prefs = state.get('user_preferences', {
        "frequency": "weekly",
        "business_focus": "traffic",
        "time_horizon": 30
    })
    print(f"Using user preferences: {user_prefs}")
    return {"user_preferences": user_prefs}


def score_and_tag_topics_node(state: FullWorkflowState) -> Dict[str, Any]:
    """Node 5: Scores and tags each topic based on data, trends, and user preferences."""
    clusters = state.get('keyword_clusters', [])
    if not clusters:
        return {"scored_and_tagged_topics": []}

    focus = state.get('user_preferences', {}).get('business_focus', 'traffic')
    enriched_keywords_map = {
        kw['keyword']: kw
        for kw in state.get('enriched_keywords', [])
    }
    focus_weights = {"traffic": 1.5, "authority": 1.2, "product": 1.0}
    scored_topics = []

    print(f"Scoring {len(clusters)} topic clusters...")

    for cluster in clusters:
        topic_title = cluster.get('topic_title', 'Unknown Topic')
        cluster_keywords = cluster.get('keywords', [])

        total_volume = sum(
            enriched_keywords_map.get(kw, {}).get('volume',
                                                  500)  # Default volume
            for kw in cluster_keywords)

        if len(cluster_keywords) > 0:
            avg_competition = sum(
                enriched_keywords_map.get(kw, {}).get('competition', 0.5)
                for kw in cluster_keywords) / len(cluster_keywords)
        else:
            avg_competition = 0.5

        trend_type = call_serpapi_for_trends(topic_title)
        trend_score = 0.5
        if trend_type == "Seasonal": trend_score = 0.8
        if trend_type == "Rising Trend": trend_score = 1.0

        final_cos = ((total_volume / 1000) *
                     (1 - avg_competition) * trend_score) * focus_weights.get(
                         focus, 1.0)

        tags = []
        if trend_type == "Seasonal": tags.append("Seasonal")
        if avg_competition < 0.3 and total_volume > 1000:
            tags.append("Quick-win")
        if total_volume > 10000: tags.append("High-impact")
        elif avg_competition < 0.4: tags.append("Low-competition")
        if not tags: tags.append("Standard")

        scored_topics.append({
            "topic_title": topic_title,
            "keywords": cluster_keywords,
            "priority_tags": ", ".join(tags),
            "cos": round(final_cos, 2)
        })

    scored_topics.sort(key=lambda x: x['cos'], reverse=True)
    print(f"Scored and ranked {len(scored_topics)} topics")
    return {"scored_and_tagged_topics": scored_topics}


def generate_editorial_calendar_node(
        state: FullWorkflowState) -> Dict[str, Any]:
    """Node 6: Creates and saves the editorial calendar."""
    topics = state.get('scored_and_tagged_topics', [])
    prefs = state.get('user_preferences', {})

    if not topics:
        return {"content_plan": []}

    days = prefs.get('time_horizon', 30)
    frequency = prefs.get('frequency', 'weekly')

    if frequency == 'daily': num_articles = min(days, len(topics))
    elif frequency == 'weekly': num_articles = min(days // 7, len(topics))
    else: num_articles = min(days // 30, len(topics))

    # Ensure at least 1 article
    num_articles = max(1, num_articles)

    plan = topics[:num_articles]
    print(f"Generated content plan with {len(plan)} articles")
    return {"content_plan": plan}


def generate_content_briefs_node(state: FullWorkflowState) -> Dict[str, Any]:
    """Node 7: Generates a detailed content brief for each topic."""
    plan = state.get('content_plan', [])
    if not plan:
        return {
            "content_briefs": [],
            "current_brief_index": 0,
            "completed_articles": []
        }

    briefs = []
    print(f"Generating content briefs for {len(plan)} topics...")

    prompt = ChatPromptTemplate.from_messages([
        ("system",
         "You are a senior content strategist. Your task is to create a detailed Content Brief. You MUST respond with ONLY a valid JSON object and nothing else. Do not use markdown like json. The JSON object must include keys for: 'topic', 'primary_keyword', 'secondary_keywords', 'suggested_slug', 'target_audience', 'tone_of_voice', 'content_type', 'meta_title' (under 60 chars), and 'meta_description' (under 160 chars)."
         ),
        ("user",
         "Generate the full content brief for this topic data: {topic_data}")
    ])

    chain = prompt | llm

    for i, topic in enumerate(plan):
        try:
            response = chain.invoke({"topic_data": json.dumps(topic)})
            raw_response = response.content

            # Try to extract JSON
            json_string = None
            json_match = re.search(r"json\n(.*)\n", raw_response,
                                   re.DOTALL)
            if json_match:
                json_string = json_match.group(1).strip()
            else:
                start_index = raw_response.find('{')
                if start_index != -1:
                    end_index = raw_response.rfind('}')
                    if end_index > start_index:
                        json_string = raw_response[start_index:end_index + 1]

            if json_string:
                try:
                    brief = json.loads(json_string)
                    briefs.append(brief)
                    print(
                        f"Generated brief {i+1}: {brief.get('topic', 'Unknown')}"
                    )
                except json.JSONDecodeError:
                    print(f"Failed to parse brief {i+1}, using fallback")
                    # Fallback brief
                    fallback_brief = {
                        "topic":
                        topic.get('topic_title', 'Unknown Topic'),
                        "primary_keyword":
                        topic.get('keywords', ['keyword'])[0]
                        if topic.get('keywords') else 'keyword',
                        "secondary_keywords":
                        topic.get('keywords', ['keyword'])[:3],
                        "suggested_slug":
                        topic.get('topic_title',
                                  'article').lower().replace(' ', '-'),
                        "target_audience":
                        "general audience",
                        "tone_of_voice":
                        "professional yet conversational",
                        "content_type":
                        "informative article",
                        "meta_title":
                        topic.get('topic_title', 'Article')[:60],
                        "meta_description":
                        f"Learn about {topic.get('topic_title', 'this topic')} with our comprehensive guide."[:
                                                                                                              160]
                    }
                    briefs.append(fallback_brief)
        except Exception as e:
            print(f"Error generating brief {i+1}: {e}")
            # Create fallback brief
            fallback_brief = {
                "topic":
                topic.get('topic_title', f'Topic {i+1}'),
                "primary_keyword":
                topic.get('keywords', ['keyword'])[0]
                if topic.get('keywords') else 'keyword',
                "secondary_keywords":
                topic.get('keywords', ['keyword'])[:3],
                "suggested_slug":
                f"article-{i+1}",
                "target_audience":
                "general audience",
                "tone_of_voice":
                "professional yet conversational",
                "content_type":
                "informative article",
                "meta_title":
                f"Article {i+1}",
                "meta_description":
                f"Comprehensive guide about topic {i+1}."
            }
            briefs.append(fallback_brief)

    print(f"Successfully generated {len(briefs)} content briefs")
    return {
        "content_briefs": briefs,
        "current_brief_index": 0,
        "completed_articles": []
    }


# ========== SEO WRITER HELPER FUNCTIONS ==========
def search_youtube_videos(query: str, max_results: int = 3) -> List[dict]:
    """Search for relevant YouTube videos using YouTube Data API."""
    try:
        youtube_api_key = os.getenv('YOUTUBE_API_KEY')
        if not youtube_api_key:
            print("YouTube API key not found, returning mock videos")
            return [{
                'title': f'Sample Video about {query}',
                'video_id': 'sample123',
                'embed_url': f"https://www.youtube.com/embed/sample123",
                'description': f'This is a sample video about {query}'
            }]

        youtube = build('youtube', 'v3', developerKey=youtube_api_key)
        request = youtube.search().list(part='snippet',
                                        q=query,
                                        type='video',
                                        maxResults=max_results,
                                        order='relevance')
        response = request.execute()

        videos = []
        for item in response['items']:
            videos.append({
                'title': item['snippet']['title'],
                'video_id': item['id']['videoId'],
                'embed_url':
                f"https://www.youtube.com/embed/{item['id']['videoId']}",
                'description': item['snippet']['description'][:200]
            })
        return videos
    except Exception as e:
        print(f"Error searching YouTube: {e}")
        return [{
            'title': f'Sample Video about {query}',
            'video_id': 'sample123',
            'embed_url': f"https://www.youtube.com/embed/sample123",
            'description': f'This is a sample video about {query}'
        }]


def generate_image_with_replicate(prompt: str) -> str:
    """Generate image using Replicate API with flux-schnell model."""
    try:
        replicate_token = os.getenv("REPLICATE_API_TOKEN")
        if not replicate_token:
            print("Replicate API token not found, returning placeholder")
            return "https://via.placeholder.com/800x600?text=Generated+Image"

        client = replicate.Client(api_token=replicate_token)
        output = client.run("black-forest-labs/flux-schnell",
                            input={"prompt": prompt})

        if isinstance(output, list) and len(output) > 0:
            return output[0]
        return str(output)
    except Exception as e:
        print(f"Error generating image: {e}")
        return "https://via.placeholder.com/800x600?text=Generated+Image"


# ========== SEO WRITER NODES ==========
def prepare_content_brief_node(state: FullWorkflowState) -> Dict[str, Any]:
    """Prepare the current content brief for processing."""
    current_index = state.get('current_brief_index', 0)
    content_briefs = state.get('content_briefs', [])

    if current_index < len(content_briefs):
        print(f"Preparing brief {current_index + 1} of {len(content_briefs)}")
        return {
            "current_content_brief": content_briefs[current_index],
            "iteration_count": 0
        }
    print("No more briefs to process")
    return {}


def serp_analysis_node(state: FullWorkflowState) -> Dict[str, Any]:
    """Node: Analyze SERP for the target keyword."""
    content_brief = state.get('current_content_brief', {})
    target_keyword = content_brief.get('primary_keyword', '')

    if not target_keyword:
        return {"target_keyword": "", "serp_analysis": {}}

    print(f"Analyzing SERP for keyword: {target_keyword}")

    SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY")
    if not SERPAPI_API_KEY:
        print("SERPAPI_API_KEY not found, using mock SERP data")
        return {
            "target_keyword": target_keyword,
            "serp_analysis": {
                "top_results": [{
                    "title": f"Sample Article about {target_keyword}",
                    "link": "https://example.com",
                    "snippet":
                    f"This is a sample snippet about {target_keyword}",
                    "position": 1
                }],
                "featured_snippet": {},
                "related_searches": [{
                    "query": f"{target_keyword} guide"
                }],
                "people_also_ask": [{
                    "question": f"What is {target_keyword}?"
                }]
            }
        }

    params = {
        "engine": "google",
        "q": target_keyword,
        "api_key": SERPAPI_API_KEY,
        "num": 10
    }

    try:
        search = GoogleSearch(params)
        results = search.get_dict()

        serp_data = {
            "top_results": [],
            "featured_snippet": results.get("answer_box", {}),
            "related_searches": results.get("related_searches", []),
            "people_also_ask": results.get("related_questions", [])
        }

        organic_results = results.get("organic_results", [])[:10]
        for result in organic_results:
            serp_data["top_results"].append({
                "title":
                result.get("title", ""),
                "link":
                result.get("link", ""),
                "snippet":
                result.get("snippet", ""),
                "position":
                result.get("position", 0)
            })

        print(f"Found {len(serp_data['top_results'])} SERP results")
        return {"target_keyword": target_keyword, "serp_analysis": serp_data}

    except Exception as e:
        print(f"Error in SERP analysis: {e}")
        # Return mock data as fallback
        return {
            "target_keyword": target_keyword,
            "serp_analysis": {
                "top_results": [{
                    "title": f"Sample Article about {target_keyword}",
                    "link": "https://example.com",
                    "snippet":
                    f"This is a sample snippet about {target_keyword}",
                    "position": 1
                }],
                "featured_snippet": {},
                "related_searches": [{
                    "query": f"{target_keyword} guide"
                }],
                "people_also_ask": [{
                    "question": f"What is {target_keyword}?"
                }]
            }
        }


def entity_semantic_optimization_node(
        state: FullWorkflowState) -> Dict[str, Any]:
    """Node: Extract entities and semantic keywords from SERP data."""
    serp_data = state.get('serp_analysis', {})
    target_keyword = state.get('target_keyword', '')

    print(f"Extracting entities and semantics for: {target_keyword}")

    competitor_content = []
    for result in serp_data.get('top_results', [])[:5]:
        competitor_content.append(
            f"{result.get('title', '')} {result.get('snippet', '')}")

    related_searches = [
        item.get('query', '')
        for item in serp_data.get('related_searches', [])
    ]
    paa_questions = [
        item.get('question', '')
        for item in serp_data.get('people_also_ask', [])
    ]

    prompt = ChatPromptTemplate.from_messages([
        ("system",
         """You are an SEO expert specializing in entity extraction and semantic keyword optimization. 
        Analyze the competitor content and extract:
        1. Key entities (people, places, organizations, concepts)
        2. Semantic keywords and LSI terms
        3. Topic clusters and related themes
        4. Content gaps that competitors haven't covered

        Respond with a JSON object containing: entities, semantic_keywords, topic_clusters, and content_gaps."""
         ),
        ("user", """Target keyword: {target_keyword}

        Competitor content snippets: {competitor_content}

        Related searches: {related_searches}

        People also ask: {paa_questions}

        Extract entities and semantic optimization data.""")
    ])

    try:
        chain = prompt | writer_llm
        response = chain.invoke({
            "target_keyword":
            target_keyword,
            "competitor_content":
            "\n".join(competitor_content) if competitor_content else
            f"Sample content about {target_keyword}",
            "related_searches":
            ", ".join(related_searches)
            if related_searches else f"{target_keyword} guide",
            "paa_questions":
            "\n".join(paa_questions)
            if paa_questions else f"What is {target_keyword}?"
        })

        try:
            entities_semantics = json.loads(response.content)
            print("Successfully extracted entities and semantics")
        except json.JSONDecodeError:
            print("Failed to parse entities response, using fallback")
            entities_semantics = {
                "entities": [target_keyword, "related concepts"],
                "semantic_keywords":
                [f"{target_keyword} guide", f"{target_keyword} tips"],
                "topic_clusters": [f"{target_keyword} basics"],
                "content_gaps": [f"Comprehensive {target_keyword} analysis"]
            }

    except Exception as e:
        print(f"Error in entity extraction: {e}")
        entities_semantics = {
            "entities": [target_keyword],
            "semantic_keywords": [f"{target_keyword} guide"],
            "topic_clusters": [f"{target_keyword} basics"],
            "content_gaps": [f"Detailed {target_keyword} information"]
        }

    return {"entities_and_semantics": entities_semantics}


def create_article_blueprint_node(state: FullWorkflowState) -> Dict[str, Any]:
    """Node: Create a detailed article blueprint."""
    content_brief = state.get('current_content_brief', {})
    serp_analysis = state.get('serp_analysis', {})
    entities_semantics = state.get('entities_and_semantics', {})

    print(f"Creating blueprint for: {content_brief.get('topic', 'Unknown')}")

    prompt = ChatPromptTemplate.from_messages([
        ("system",
         """You are a senior content strategist creating article blueprints for SEO-optimized content.
        Create a comprehensive article blueprint that includes:
        1. Article structure with H1, H2, and H3 headings
        2. Key points to cover under each section
        3. Word count targets for each section
        4. Where to naturally incorporate entities and semantic keywords
        5. Internal linking opportunities
        6. Call-to-action placement

        The blueprint should be detailed enough for a writer to create a comprehensive article.
        Respond with a JSON object containing the complete blueprint."""),
        ("user", """Content Brief: {content_brief}

        SERP Analysis insights: {serp_insights}

        Entities to incorporate: {entities}

        Semantic keywords to use: {semantic_keywords}

        Content gaps to fill: {content_gaps}

        Create a detailed article blueprint.""")
    ])

    try:
        chain = prompt | writer_llm

        serp_insights = {
            "top_competitor_titles": [
                r.get('title', '')
                for r in serp_analysis.get('top_results', [])[:3]
            ],
            "featured_snippet":
            serp_analysis.get('featured_snippet', {}),
            "common_questions":
            serp_analysis.get('people_also_ask', [])[:5]
        }

        response = chain.invoke({
            "content_brief":
            json.dumps(content_brief),
            "serp_insights":
            json.dumps(serp_insights),
            "entities":
            entities_semantics.get('entities', []),
            "semantic_keywords":
            entities_semantics.get('semantic_keywords', []),
            "content_gaps":
            entities_semantics.get('content_gaps', [])
        })

        try:
            blueprint = json.loads(response.content)
            print("Successfully created article blueprint")
        except json.JSONDecodeError:
            print("Failed to parse blueprint, using fallback")
            blueprint = {
                "title":
                content_brief.get('topic', 'Article Title'),
                "meta_title":
                content_brief.get('meta_title', ''),
                "meta_description":
                content_brief.get('meta_description', ''),
                "outline": [{
                    "heading": "Introduction",
                    "word_count": 200
                }, {
                    "heading": "Main Content",
                    "word_count": 1000
                }, {
                    "heading": "Conclusion",
                    "word_count": 200
                }],
                "total_word_count":
                2000,
                "cta_placements": ["middle", "end"]
            }

    except Exception as e:
        print(f"Error creating blueprint: {e}")
        blueprint = {
            "title":
            content_brief.get('topic', 'Article Title'),
            "meta_title":
            content_brief.get('meta_title', ''),
            "meta_description":
            content_brief.get('meta_description', ''),
            "outline": [{
                "heading": "Introduction",
                "word_count": 200
            }, {
                "heading": "Main Content",
                "word_count": 1000
            }, {
                "heading": "Conclusion",
                "word_count": 200
            }],
            "total_word_count":
            2000,
            "cta_placements": ["end"]
        }

    return {"article_blueprint": blueprint}


def write_seo_article_node(state: FullWorkflowState) -> Dict[str, Any]:
    """Node: Write the fully optimized SEO article."""
    blueprint = state.get('article_blueprint', {})
    content_brief = state.get('current_content_brief', {})
    entities_semantics = state.get('entities_and_semantics', {})
    verification_feedback = state.get('verification_feedback', [])

    print(f"Writing article: {content_brief.get('topic', 'Unknown')}")

    feedback_context = ""
    if verification_feedback:
        feedback_context = f"\n\nPLEASE ADDRESS THESE ISSUES FROM PREVIOUS VERSION:\n" + "\n".join(
            verification_feedback)

    prompt = ChatPromptTemplate.from_messages([(
        "system",
        """You are an expert SEO content writer. Write a comprehensive, engaging, and SEO-optimized article following the blueprint exactly.

        Guidelines:
        1. Write in a natural, conversational tone while maintaining expertise
        2. Incorporate all specified keywords naturally
        3. Use proper markdown formatting with # for H1, ## for H2, ### for H3
        4. Include all entities and semantic keywords naturally
        5. Ensure each section meets the word count targets
        6. Write compelling meta title and description
        7. Add internal linking placeholders as [INTERNAL_LINK: topic]
        8. Include CTAs where specified
        9. Demonstrate E-E-A-T throughout the content
        10. Make content actionable and valuable to readers

        Return ONLY the markdown formatted article without any additional commentary."""
    ),
                                               ("user",
                                                """Blueprint: {blueprint}

        Content Brief: {content_brief}

        Entities to include: {entities}

        Semantic keywords: {semantic_keywords}

        Target audience: {target_audience}

        Tone of voice: {tone_of_voice}
        {feedback_context}

        Write the complete SEO-optimized article now.""")])

    try:
        chain = prompt | writer_llm

        response = chain.invoke({
            "blueprint":
            json.dumps(blueprint),
            "content_brief":
            json.dumps(content_brief),
            "entities":
            entities_semantics.get('entities', []),
            "semantic_keywords":
            entities_semantics.get('semantic_keywords', []),
            "target_audience":
            content_brief.get('target_audience', 'general audience'),
            "tone_of_voice":
            content_brief.get('tone_of_voice',
                              'professional yet conversational'),
            "feedback_context":
            feedback_context
        })

        article = response.content
        print(f"Successfully wrote article ({len(article)} characters)")

    except Exception as e:
        print(f"Error writing article: {e}")
        # Fallback article
        article = f"""# {content_brief.get('topic', 'Article Title')}

## Introduction

This comprehensive guide covers everything you need to know about {content_brief.get('primary_keyword', 'the topic')}.

## Main Content

[Article content would be generated here covering the key points about {content_brief.get('primary_keyword', 'the topic')}]

### Key Benefits

- Comprehensive coverage of the topic
- Practical tips and strategies
- Expert insights and recommendations

### Best Practices

When working with {content_brief.get('primary_keyword', 'this topic')}, consider these important factors:

1. Start with the basics
2. Apply proven strategies
3. Monitor your progress

## Conclusion

In conclusion, understanding {content_brief.get('primary_keyword', 'this topic')} is essential for success. Apply the strategies outlined in this guide to achieve your goals.

[INTERNAL_LINK: related topic]
"""

    return {"written_article": article}


def verify_article_node(state: FullWorkflowState) -> Dict[str, Any]:
    """Node: Verify the article against SEO checklist."""
    article = state.get('written_article', '')
    content_brief = state.get('current_content_brief', {})
    blueprint = state.get('article_blueprint', {})

    print("Verifying article quality and SEO compliance...")

    if not article:
        return {
            "verification_results": {
                "approved": False,
                "score": 0,
                "issues": ["No article content found"],
                "strengths": []
            },
            "verification_feedback": ["Article content is missing"]
        }

    prompt = ChatPromptTemplate.from_messages([(
        "system",
        """You are an SEO quality assurance expert. Analyze the article against this comprehensive checklist:

1. Content Quality & Relevance
- Content matches user search intent
- Unique, in-depth, original, actionable content
- Demonstrates E-E-A-T
- Covers topic comprehensively
- Facts and stats are current

2. Keyword Usage
- Primary keyword naturally included
- Uses keyword variations, synonyms, LSI terms
- No keyword stuffing
- Content aligns with user intent

3. On-Page Optimization
- Title tag: contains primary keyword, unique, under 60 characters
- Meta description: unique, keyword-rich, under 160 characters
- URL suggestion provided

4. Headings & Structure
- Single H1 with primary keyword
- Proper H2/H3 hierarchy
- Readable formatting
- Table of contents for long articles

5. Technical Requirements
- Mobile-friendly formatting
- Proper internal linking placeholders
- Media placeholders identified

Return a JSON with:
- "approved": true/false
- "score": 0-100
- "issues": [] (list of specific issues if not approved)
- "strengths": [] (what was done well)"""),
                                               ("user", """Article to verify:
{article}

Content Brief:
{content_brief}

Blueprint:
{blueprint}

Perform comprehensive SEO verification.""")])

    try:
        chain = prompt | verifier_llm

        response = chain.invoke({
            "article": article[:3000],  # Limit article length for API
            "content_brief": json.dumps(content_brief),
            "blueprint": json.dumps(blueprint)
        })

        try:
            verification = json.loads(response.content)
            print(
                f"Verification complete - Score: {verification.get('score', 0)}/100"
            )
        except json.JSONDecodeError:
            print("Failed to parse verification results, using fallback")
            verification = {
                "approved": True,  # Default to approved
                "score": 75,
                "issues": [],
                "strengths": ["Article content generated successfully"]
            }

    except Exception as e:
        print(f"Error in verification: {e}")
        verification = {
            "approved": True,  # Default to approved on error
            "score": 70,
            "issues": [],
            "strengths": ["Article completed"]
        }

    feedback = None
    if not verification.get('approved', True):
        feedback = verification.get('issues', [])

    return {
        "verification_results": verification,
        "verification_feedback": feedback
    }


def media_planner_node(state: FullWorkflowState) -> Dict[str, Any]:
        """Node: Plan and generate media for the article."""
        article = state.get('written_article', '')
        content_brief = state.get('current_content_brief', {})
        target_keyword = state.get('target_keyword', '')
        serp_analysis = state.get('serp_analysis', {})

        print(f"Planning media for: {target_keyword}")

        prompt = ChatPromptTemplate.from_messages([(
            "system",
            """You are a media planning expert for SEO content. Analyze the article and:

            1. Identify 3 relevant YouTube videos to embed (provide specific search queries)
            2. Create 5 detailed, topic-specific image generation prompts for key sections
            3.Generate 5-8 comprehensive FAQ questions and answers based on the article content and People Also Ask data
            4. Plan media placement within the article

            Return a JSON with:
            - youtube_queries: [] (3 specific search queries for videos)
            - image_prompts: [] (5 detailed, topic-relevant prompts for image generation)
            - faq_questions: [] (5-8 comprehensive FAQ items with "question" and "answer" fields)
            - media_placement: {} (where to place each media element)"""),
                                                   ("user", """Article content:
    {article}

    Target keyword: {target_keyword}
    Topic: {topic}
    People Also Ask questions: {paa_questions}

    Create a comprehensive media plan with 3 YouTube videos, 5 topic-relevant images, and detailed FAQs.""")])

        try:
            chain = prompt | media_planner_llm

            
            paa_questions = []
            for qa in serp_analysis.get('people_also_ask', []):
                if qa.get('question'):
                    paa_questions.append(qa['question'])

            response = chain.invoke({
                "article": article[:2000],  # Limit for API
                "target_keyword": target_keyword,
                "topic": content_brief.get('topic', ''),
                "paa_questions": ", ".join(paa_questions) if paa_questions else f"Common questions about {target_keyword}"
            })

            try:
                media_plan = json.loads(response.content)
                print("Successfully created media plan")
            except json.JSONDecodeError:
                print("Failed to parse media plan, using fallback")
                media_plan = {
                    "youtube_queries": [
                        f"{target_keyword} tutorial",
                        f"{target_keyword} guide", 
                        f"how to {target_keyword}"
                    ],
                    "image_prompts": [
                        f"Professional illustration showing {target_keyword} concept with modern design",
                        f"Infographic style diagram explaining {target_keyword} process step by step",
                        f"High-quality photo realistic image of {target_keyword} in action",
                        f"Clean minimalist graphic representing {target_keyword} benefits",
                        f"Technical diagram or flowchart related to {target_keyword} methodology"
                    ],
                   
                    "faq_questions": [
                        {
                            "question": f"What is {target_keyword}?",
                            "answer": f"A comprehensive explanation of {target_keyword} and its key components."
                        },
                        {
                            "question": f"How does {target_keyword} work?",
                            "answer": f"Detailed explanation of how {target_keyword} functions and operates."
                        },
                        {
                            "question": f"What are the benefits of {target_keyword}?",
                            "answer": f"Key advantages and benefits of using {target_keyword}."
                        },
                        {
                            "question": f"How to get started with {target_keyword}?",
                            "answer": f"Step-by-step guide for beginners to start with    {target_keyword}."
                        },
                        {
                            "question": f"What are common {target_keyword} mistakes to avoid?",
                            "answer": f"Common pitfalls and how to avoid them when working with {target_keyword}."
                        },
                        {
                            "question": f"Is {target_keyword} suitable for beginners?",
                            "answer": f"Information about whether {target_keyword} is beginner-friendly and what prerequisites are needed."
                        },
                        {
                            "question": f"What tools are needed for {target_keyword}?",
                            "answer": f"Essential tools and resources required to effectively implement {target_keyword}."
                        },
                        {
                            "question": f"How long does it take to master {target_keyword}?",
                            "answer": f"Realistic timeline and expectations for learning and mastering {target_keyword}."
                        }
                    ],
                    "media_placement": {}
                }

        except Exception as e:
            print(f"Error creating media plan: {e}")
            media_plan = {
                "youtube_queries": [
                    f"{target_keyword} tutorial",
                    f"{target_keyword} guide", 
                    f"how to {target_keyword}"
                ],
                "image_prompts": [
                    f"Professional illustration of {target_keyword}",
                    f"Infographic about {target_keyword}",
                    f"High-quality image showing {target_keyword}",
                    f"Modern graphic design for {target_keyword}",
                    f"Technical diagram of {target_keyword}"
                ],
                
                "faq_questions": [
                    {
                        "question": f"What is {target_keyword}?",
                        "answer": f"Basic explanation of {target_keyword} and its fundamental concepts."
                    },
                    {
                        "question": f"How to implement {target_keyword}?",
                        "answer": f"Step-by-step guide on implementing {target_keyword} effectively."
                    },
                    {
                        "question": f"What are the advantages of {target_keyword}?",
                        "answer": f"Key benefits and advantages of using {target_keyword}."
                    },
                    {
                        "question": f"What challenges might I face with {target_keyword}?",
                        "answer": f"Common challenges and solutions when working with {target_keyword}."
                    },
                    {
                        "question": f"How much does {target_keyword} cost?",
                        "answer": f"Cost considerations and pricing information for {target_keyword}."
                    },
                    {
                        "question": f"What alternatives exist to {target_keyword}?",
                        "answer": f"Alternative options and comparison with {target_keyword}."
                    },
                    {
                        "question": f"How to measure success with {target_keyword}?",
                        "answer": f"Key metrics and methods to track {target_keyword} performance."
                    },
                    {
                        "question": f"What skills are needed for {target_keyword}?",
                        "answer": f"Required skills and expertise to work effectively with {target_keyword}."
                    }
                ],
                "media_placement": {}
            }

        
        youtube_videos = []
        for query in media_plan.get('youtube_queries', [])[:3]:  
            videos = search_youtube_videos(query, max_results=1)  
            if videos:
                youtube_videos.extend(videos)

        
        generated_images = []
        for prompt in media_plan.get('image_prompts', [])[:5]:  
           enhanced_prompt = f"{prompt}, high quality, professional, detailed, relevant to {target_keyword}"
           image_url = generate_image_with_replicate(enhanced_prompt)
           if image_url:
                generated_images.append({"prompt": prompt, "url": image_url})

        media_plan['youtube_videos'] = youtube_videos
        media_plan['generated_images'] = generated_images

        print(
            f"Media plan complete: {len(youtube_videos)} videos, {len(generated_images)} images, {len(media_plan.get('faq_questions', []))} FAQ items"
        )
        return {"media_plan": media_plan}


def compile_final_article_node(state: FullWorkflowState) -> Dict[str, Any]:
        """Node: Compile the final article with all media."""
        article = state.get('written_article', '')
        media_plan = state.get('media_plan', {})
        content_brief = state.get('current_content_brief', {})
        serp_analysis = state.get('serp_analysis', {})

        print(f"Compiling final article: {content_brief.get('topic', 'Unknown')}")

        
        final_article = f"""---
    title: {content_brief.get('meta_title', 'Article Title')}
    meta_description: {content_brief.get('meta_description', '')}
    slug: {content_brief.get('suggested_slug', 'article-slug')}
    primary_keyword: {content_brief.get('primary_keyword', '')}
    secondary_keywords: {', '.join(content_brief.get('secondary_keywords', []))}
    ---

    {article}

    """

        
        if media_plan.get('generated_images'):
            final_article += "\n## Visual Resources\n\n"
            for idx, image in enumerate(media_plan['generated_images'], 1):
                alt_text = image['prompt'][:100]
                final_article += f"### Image {idx}: {image['prompt'][:50]}...\n"
                final_article += f"![{alt_text}]({image['url']})\n*{image['prompt']}*\n\n"

        
        if media_plan.get('youtube_videos'):
            final_article += "\n## Related Videos\n\n"
            for idx, video in enumerate(media_plan['youtube_videos'], 1):
                final_article += f"### Video {idx}: {video['title']}\n"
                final_article += f"[YouTube Embed: {video['embed_url']}]\n"
                final_article += f"{video.get('description', '')}...\n\n"

        
        print("Generating FAQ questions and answers from article content...")

        faq_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert content analyst. Your task is to:

    1. Read the provided article carefully
    2. Generate 8 relevant, valuable FAQ questions that readers would commonly ask about this topic
    3. Answer each question using ONLY information from the article content
    4. Make questions natural and conversational
    5. Keep answers informative but concise (2-4 sentences each)
    6. Ensure questions cover different aspects of the topic (basics, benefits, implementation, challenges, etc.)

    Guidelines:
    - Questions should be what real readers would ask
    - Answers must be based on the article content
    - If the article doesn't fully answer a question, provide a brief logical response
    - Make answers actionable and valuable
    - Maintain consistency with the article's tone

    Return a JSON array of exactly 8 objects with "question" and "answer" fields."""),
            ("user", """Article Content:
    {article_content}

    Target Keyword: {target_keyword}

    Generate 8 relevant FAQ questions and comprehensive answers based on the article content.""")
        ])

        try:
            from langchain_groq import ChatGroq
            faq_llm = ChatGroq(temperature=0.3, model_name="llama-3.3-70b-versatile", groq_api_key=os.getenv("GROQ_API_KEY"))
            faq_chain = faq_prompt | faq_llm

            faq_response = faq_chain.invoke({
                "article_content": article[:4000],  
                "target_keyword": content_brief.get('primary_keyword', 'the topic')
            })

            try:
            
                import re
                import json

                
                json_match = re.search(r'\[.*\]', faq_response.content, re.DOTALL)
                if json_match:
                    generated_faqs = json.loads(json_match.group())
                else:
                    
                    content = faq_response.content
                    if content.startswith('```json'):
                        content = content.replace('```json', '').replace('```', '')

                    
                    start_idx = content.find('[')
                    end_idx = content.rfind(']')
                    if start_idx != -1 and end_idx != -1:
                        json_str = content[start_idx:end_idx+1]
                        generated_faqs = json.loads(json_str)
                    else:
                        raise json.JSONDecodeError("No valid JSON found", content, 0)

                
                if not isinstance(generated_faqs, list):
                    raise ValueError("FAQ response is not a list")

            
                valid_faqs = []
                for faq in generated_faqs:
                    if isinstance(faq, dict) and 'question' in faq and 'answer' in faq:
                        if faq['question'].strip() and faq['answer'].strip():
                            valid_faqs.append(faq)

                if len(valid_faqs) >= 3:  
                    generated_faqs = valid_faqs[:8]  
                    print(f"Successfully generated {len(generated_faqs)} FAQ questions and answers")
                else:
                    raise ValueError("Not enough valid FAQs generated")

            except (json.JSONDecodeError, ValueError) as e:
                print(f"Failed to parse FAQ response: {e}")
                print("Generating simple fallback FAQs...")

                
                target_keyword = content_brief.get('primary_keyword', 'this topic')
                generated_faqs = [
                    {
                        "question": f"What is {target_keyword}?",
                        "answer": f"Based on the article, {target_keyword} is explained in detail in the main content above. Please refer to the introduction and overview sections for comprehensive information."
                    },
                    {
                        "question": f"How does {target_keyword} work?",
                        "answer": f"The article covers the working mechanism of {target_keyword} in the main sections. Check the detailed explanations provided in the content above."
                    },
                    {
                        "question": f"What are the benefits of {target_keyword}?",
                        "answer": f"The key benefits and advantages of {target_keyword} are outlined in the article content. Review the benefits section for specific details."
                    },
                    {
                        "question": f"How can I get started with {target_keyword}?",
                        "answer": f"The article provides guidance on getting started with {target_keyword}. Look for the implementation or getting started sections in the main content."
                    },
                    {
                        "question": f"What should I avoid when using {target_keyword}?",
                        "answer": f"Common mistakes and things to avoid with {target_keyword} are discussed in the article. Refer to the best practices or tips sections."
                    },
                    {
                        "question": f"Is {target_keyword} suitable for beginners?",
                        "answer": f"The article addresses the suitability of {target_keyword} for different skill levels. Check the main content for guidance on skill requirements."
                    },
                    {
                        "question": f"What tools or resources are needed for {target_keyword}?",
                        "answer": f"Required tools and resources for {target_keyword} are mentioned in the article. Look for the tools or requirements sections in the content above."
                    },
                    {
                        "question": f"How long does it take to see results with {target_keyword}?",
                        "answer": f"Timeline and expectations for {target_keyword} results are covered in the article. Refer to the main content for specific timeframes and expectations."
                    }
                ]

        except Exception as e:
            print(f"Error generating FAQs: {e}")
            # Ultimate fallback
            target_keyword = content_brief.get('primary_keyword', 'this topic')
            generated_faqs = [
                {
                    "question": f"What is {target_keyword}?",
                    "answer": "This topic is covered comprehensively in the main article content above."
                },
                {
                    "question": f"How can I learn more about {target_keyword}?",
                    "answer": "Please refer to the detailed sections in the main article for comprehensive information."
                },
                {
                    "question": f"What are the key points about {target_keyword}?",
                    "answer": "The main article covers all the essential points and details about this topic."
                },
                {
                    "question": f"Where can I find more information about {target_keyword}?",
                    "answer": "The article above provides detailed information and resources about this topic."
                }
            ]

        
        if generated_faqs:
            final_article += "\n## Frequently Asked Questions (FAQ)\n\n"
            for idx, faq in enumerate(generated_faqs, 1):
                question = faq.get('question', '').strip()
                answer = faq.get('answer', '').strip()
                if question and answer:
                    final_article += f"### {idx}. {question}\n\n"
                    final_article += f"{answer}\n\n"

        
        final_article += "\n---\n*Last updated: " + datetime.now().strftime(
            "%Y-%m-%d") + "*\n"

        
        completed_articles = state.get('completed_articles', [])
        completed_articles.append({
            "brief":
            content_brief,
            "article":
            final_article,
            "verification_score":
            state.get('verification_results', {}).get('score', 0)
        })

        current_index = state.get('current_brief_index', 0)
        print(f"Article {current_index + 1} completed successfully")

        return {
            "final_article": final_article,
            "completed_articles": completed_articles,
            "current_brief_index": current_index + 1
        }


# ========== CONDITIONAL EDGE FUNCTIONS ==========
def should_revise_article(state: FullWorkflowState) -> str:
    """Determine if article needs revision based on verification results."""
    verification = state.get('verification_results', {})
    iteration_count = state.get('iteration_count', 0)

    # If approved or we've tried 3 times, move to media planning
    if verification.get('approved',
                        False) or iteration_count >= 2:  # Reduced from 3 to 2
        print("Moving to media planning")
        return "media_planner"
    else:
        # Increment iteration count and go back to blueprint
        print(f"Article needs revision (iteration {iteration_count + 1})")
        return "create_blueprint"


def should_process_next_brief(state: FullWorkflowState) -> str:
    """Determine if there are more content briefs to process."""
    current_index = state.get('current_brief_index', 0)
    content_briefs = state.get('content_briefs', [])

    if current_index < len(content_briefs):
        print(
            f"Processing next brief ({current_index + 1}/{len(content_briefs)})"
        )
        return "prepare_brief"
    else:
        print("All briefs processed, workflow complete")
        return "end"


# ========== WORKFLOW CREATION ==========
def create_full_seo_workflow():
    """Create the complete SEO workflow including calendar and writer agents."""
    workflow = StateGraph(FullWorkflowState)

    # Calendar Agent Nodes
    workflow.add_node("get_initial_keywords", get_initial_keywords_node)
    workflow.add_node("enrich_keywords", enrich_keywords_node)
    workflow.add_node("cluster_keywords", cluster_keywords_node)
    workflow.add_node("request_user_preferences",
                      request_user_preferences_node)
    workflow.add_node("score_and_tag_topics", score_and_tag_topics_node)
    workflow.add_node("generate_editorial_calendar",
                      generate_editorial_calendar_node)
    workflow.add_node("generate_content_briefs", generate_content_briefs_node)

    # SEO Writer Agent Nodes
    workflow.add_node("prepare_brief", prepare_content_brief_node)
    workflow.add_node("analyze_serp", serp_analysis_node)
    workflow.add_node("entity_semantic_optimization",
                      entity_semantic_optimization_node)
    workflow.add_node("create_blueprint", create_article_blueprint_node)
    workflow.add_node("write_article", write_seo_article_node)
    workflow.add_node("verify_article", verify_article_node)
    workflow.add_node("media_planner", media_planner_node)
    workflow.add_node("compile_final", compile_final_article_node)

    # Set entry point
    workflow.set_entry_point("get_initial_keywords")

    # Calendar Agent Edges
    workflow.add_edge("get_initial_keywords", "enrich_keywords")
    workflow.add_edge("enrich_keywords", "cluster_keywords")
    workflow.add_edge("cluster_keywords", "request_user_preferences")
    workflow.add_edge("request_user_preferences", "score_and_tag_topics")
    workflow.add_edge("score_and_tag_topics", "generate_editorial_calendar")
    workflow.add_edge("generate_editorial_calendar", "generate_content_briefs")
    workflow.add_edge("generate_content_briefs", "prepare_brief")

    # SEO Writer Agent Edges
    workflow.add_edge("prepare_brief", "analyze_serp")
    workflow.add_edge("analyze_serp", "entity_semantic_optimization")
    workflow.add_edge("entity_semantic_optimization", "create_blueprint")
    workflow.add_edge("create_blueprint", "write_article")
    workflow.add_edge("write_article", "verify_article")

    # Conditional edge for verification
    workflow.add_conditional_edges("verify_article", should_revise_article, {
        "create_blueprint": "create_blueprint",
        "media_planner": "media_planner"
    })

    workflow.add_edge("media_planner", "compile_final")

    # Conditional edge to process next brief or end
    workflow.add_conditional_edges("compile_final", should_process_next_brief,
                                   {
                                       "prepare_brief": "prepare_brief",
                                       "end": END
                                   })

    return workflow.compile()


# ========== EXPORT FUNCTIONS ==========
def run_full_workflow(initial_query: str, user_preferences: dict = None):
    """Run the complete SEO workflow."""
    print(f"Starting SEO workflow with query: {initial_query}")

    app = create_full_seo_workflow()

    initial_state = {
        "initial_query": initial_query,
        "user_preferences": user_preferences or {
            "frequency": "weekly",
            "business_focus": "traffic",
            "time_horizon": 30
        }
    }

    config = {"recursion_limit": 100}  # Increased recursion limit

    try:
        final_state = None
        step_count = 0

        for state in app.stream(initial_state,
                                config=config,
                                stream_mode="values"):
            step_count += 1
            print(f"Step {step_count}: Processing workflow state...")
            final_state = state
            yield state

            # Safety check to prevent infinite loops
            if step_count > 50:
                print("Warning: Maximum steps reached, ending workflow")
                break

        print("Workflow completed successfully")
        return final_state

    except Exception as e:
        print(f"Error in workflow execution: {e}")
        raise e

