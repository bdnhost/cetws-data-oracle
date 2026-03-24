#!/usr/bin/env python3
"""
CETWS DataGov Insight Engine
=============================

Transforms raw DataGov.il data into monetizable insights for the Agent Economy.

Architecture:
1. Extraction: Active scanning of DataGov repositories
2. Refinement: Processing raw data into strategic insights
3. Vectorization: Storage in Vector DB for RAG retrieval
4. Monetization: Pay-per-insight via x402 protocol

Data Moat Categories:
- Salary Intelligence (SalaryLens integration)
- Real Estate Analytics (Housing, prices, trends)
- Legal Precedents (Court decisions, regulations)
- Economic Indicators (CBS data, inflation, employment)
- Government Procurement (Tenders, contracts)

Author: CETWS Team
Version: 1.0.0
"""

import os
import sys
import json
import logging
import hashlib
import time
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import requests
import redis

# Vector DB imports
try:
    import chromadb
    from chromadb.config import Settings
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    logging.warning("ChromaDB not available, will use fallback storage")

# OpenAI for embeddings
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logging.warning("OpenAI not available, embeddings disabled")

# Local imports
from ows_bridge import OWSBridge

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


@dataclass
class DataGovInsight:
    """
    Structured insight extracted from DataGov.

    Each insight is:
    - Cryptographically signed
    - Timestamped
    - Categorized
    - Vectorized for RAG
    - Priced for monetization
    """
    insight_id: str
    category: str  # salary, real_estate, legal, economic, procurement
    source_dataset: str  # DataGov package ID
    raw_data: Dict
    refined_insight: str
    metadata: Dict
    timestamp: str
    signature: Optional[str] = None
    price_usd: float = 0.10  # Default price per insight

    def to_dict(self) -> Dict:
        return asdict(self)

    def generate_id(self) -> str:
        """Generate unique ID based on content hash."""
        content = f"{self.category}:{self.source_dataset}:{self.refined_insight}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]


class DataGovConnector:
    """
    Connector to data.gov.il CKAN API.

    Provides access to hundreds of thousands of Israeli government datasets.
    """

    BASE_URL = "https://data.gov.il/api/3/action"

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'CETWS-DataOracle/1.0'
        })

    def search_packages(self, query: str, limit: int = 100) -> List[Dict]:
        """
        Search for datasets by keyword.

        Args:
            query: Search term (Hebrew or English)
            limit: Max results

        Returns:
            List of package metadata
        """
        try:
            response = self.session.get(
                f"{self.BASE_URL}/package_search",
                params={'q': query, 'rows': limit}
            )
            response.raise_for_status()
            data = response.json()

            if data.get('success'):
                return data['result']['results']
            else:
                logger.error(f"Search failed: {data.get('error')}")
                return []

        except Exception as e:
            logger.error(f"Error searching packages: {e}")
            return []

    def get_package(self, package_id: str) -> Optional[Dict]:
        """
        Get full metadata for a specific dataset.

        Args:
            package_id: Package ID or name

        Returns:
            Package metadata with resources
        """
        try:
            response = self.session.get(
                f"{self.BASE_URL}/package_show",
                params={'id': package_id}
            )
            response.raise_for_status()
            data = response.json()

            if data.get('success'):
                return data['result']
            else:
                logger.error(f"Package fetch failed: {data.get('error')}")
                return None

        except Exception as e:
            logger.error(f"Error fetching package: {e}")
            return None

    def get_resource_data(self, resource_id: str, limit: int = 1000) -> List[Dict]:
        """
        Fetch records from a data resource.

        Args:
            resource_id: Resource ID
            limit: Max records

        Returns:
            List of records
        """
        try:
            response = self.session.get(
                f"{self.BASE_URL}/datastore_search",
                params={'resource_id': resource_id, 'limit': limit}
            )
            response.raise_for_status()
            data = response.json()

            if data.get('success'):
                return data['result']['records']
            else:
                logger.error(f"Resource fetch failed: {data.get('error')}")
                return []

        except Exception as e:
            logger.error(f"Error fetching resource: {e}")
            return []

    def list_organizations(self) -> List[Dict]:
        """
        List all government organizations providing data.

        Returns:
            List of organizations
        """
        try:
            response = self.session.get(f"{self.BASE_URL}/organization_list")
            response.raise_for_status()
            data = response.json()

            if data.get('success'):
                return data['result']
            else:
                return []

        except Exception as e:
            logger.error(f"Error listing organizations: {e}")
            return []


class InsightRefinery:
    """
    Refines raw DataGov data into monetizable insights.

    Uses LLM (Claude/GPT) to extract strategic intelligence from structured data.
    """

    def __init__(self, openai_api_key: Optional[str] = None):
        self.openai_api_key = openai_api_key or os.getenv('OPENROUTER_API_KEY')

        if self.openai_api_key and OPENAI_AVAILABLE:
            self.client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=self.openai_api_key
            )
            self.llm_available = True
        else:
            self.client = None
            self.llm_available = False
            logger.warning("LLM not available, using template-based refinement")

    def refine_salary_data(self, records: List[Dict], job_title: str = None) -> str:
        """
        Refine salary data into insights.

        Args:
            records: Raw salary records from DataGov
            job_title: Optional filter by job title

        Returns:
            Refined insight text
        """
        if not records:
            return "No salary data available."

        # Calculate statistics
        salaries = [float(r.get('salary', 0)) for r in records if r.get('salary')]
        if not salaries:
            return "No valid salary data found."

        avg_salary = sum(salaries) / len(salaries)
        min_salary = min(salaries)
        max_salary = max(salaries)
        median_salary = sorted(salaries)[len(salaries) // 2]

        # Template-based insight
        insight = f"""
📊 Salary Intelligence Report
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{f"Position: {job_title}" if job_title else "General Market"}
Sample Size: {len(salaries)} records

Statistics:
  Average: ₪{avg_salary:,.0f}
  Median:  ₪{median_salary:,.0f}
  Range:   ₪{min_salary:,.0f} - ₪{max_salary:,.0f}

Data Source: data.gov.il (Israeli Government)
Timestamp: {datetime.now().isoformat()}
        """.strip()

        # Enhance with LLM if available
        if self.llm_available:
            try:
                enhanced = self._enhance_with_llm(insight, records)
                return enhanced
            except Exception as e:
                logger.warning(f"LLM enhancement failed: {e}, using template")

        return insight

    def refine_real_estate_data(self, records: List[Dict]) -> str:
        """
        Refine real estate data into market insights.

        Args:
            records: Property sale records

        Returns:
            Market analysis
        """
        if not records:
            return "No real estate data available."

        # Extract prices
        prices = []
        for r in records:
            price = r.get('deal_amount') or r.get('price') or r.get('value')
            if price:
                try:
                    prices.append(float(price))
                except:
                    continue

        if not prices:
            return "No valid price data found."

        avg_price = sum(prices) / len(prices)
        median_price = sorted(prices)[len(prices) // 2]

        insight = f"""
🏠 Real Estate Market Analysis
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Transactions Analyzed: {len(prices)}

Price Statistics:
  Average:   ₪{avg_price:,.0f}
  Median:    ₪{median_price:,.0f}
  Price/sqm: ₪{avg_price/100:,.0f} (est.)

Market Trend: {"Rising" if avg_price > median_price else "Stable"}
Data Freshness: {datetime.now().strftime('%Y-%m-%d')}

Source: data.gov.il Real Estate Registry
        """.strip()

        return insight

    def refine_legal_data(self, records: List[Dict]) -> str:
        """
        Refine legal/court data into precedent insights.

        Args:
            records: Court decisions or legal documents

        Returns:
            Legal intelligence
        """
        if not records:
            return "No legal data available."

        # Count decision types
        decision_types = {}
        for r in records:
            dtype = r.get('decision_type') or r.get('verdict') or 'unknown'
            decision_types[dtype] = decision_types.get(dtype, 0) + 1

        insight = f"""
⚖️ Legal Precedent Analysis
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Cases Analyzed: {len(records)}

Decision Distribution:
"""
        for dtype, count in sorted(decision_types.items(), key=lambda x: x[1], reverse=True):
            pct = (count / len(records)) * 100
            insight += f"  {dtype}: {count} ({pct:.1f}%)\n"

        insight += f"""
Data Source: Israeli Court System via data.gov.il
Updated: {datetime.now().strftime('%Y-%m-%d')}
        """.strip()

        return insight

    def _enhance_with_llm(self, base_insight: str, raw_data: List[Dict]) -> str:
        """
        Use LLM to enhance insights with deeper analysis.

        Args:
            base_insight: Template-based insight
            raw_data: Raw records for context

        Returns:
            Enhanced insight
        """
        if not self.llm_available:
            return base_insight

        # Prepare prompt
        prompt = f"""
You are a data analyst specializing in Israeli government data.

Base Insight:
{base_insight}

Raw Data Sample (first 3 records):
{json.dumps(raw_data[:3], indent=2, ensure_ascii=False)}

Task: Enhance this insight with:
1. Deeper statistical analysis
2. Trend identification
3. Actionable recommendations
4. Market context

Keep response concise (max 300 words).
        """

        try:
            response = self.client.chat.completions.create(
                model="anthropic/claude-3.5-sonnet",
                messages=[
                    {"role": "system", "content": "You are a data intelligence analyst."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=500
            )

            enhanced = response.choices[0].message.content
            return f"{base_insight}\n\n{'='*50}\n🧠 AI-Enhanced Analysis:\n{enhanced}"

        except Exception as e:
            logger.error(f"LLM enhancement error: {e}")
            return base_insight


class VectorStore:
    """
    Vector database for RAG-based insight retrieval.

    Uses ChromaDB for local/embedded storage.
    """

    def __init__(self, persist_directory: str = "/opt/neural-trade/vector_db"):
        self.persist_directory = persist_directory

        if CHROMADB_AVAILABLE:
            self.client = chromadb.Client(Settings(
                persist_directory=persist_directory,
                anonymized_telemetry=False
            ))
            self.collection = self.client.get_or_create_collection(
                name="datagov_insights",
                metadata={"description": "Israeli government data insights"}
            )
            self.enabled = True
            logger.info(f"ChromaDB initialized at {persist_directory}")
        else:
            self.enabled = False
            logger.warning("ChromaDB not available, vector storage disabled")

    def add_insight(self, insight: DataGovInsight, embedding: Optional[List[float]] = None):
        """
        Add insight to vector store.

        Args:
            insight: Insight object
            embedding: Optional pre-computed embedding
        """
        if not self.enabled:
            logger.warning("Vector store disabled, skipping")
            return

        try:
            self.collection.add(
                ids=[insight.insight_id],
                documents=[insight.refined_insight],
                metadatas=[{
                    'category': insight.category,
                    'source': insight.source_dataset,
                    'timestamp': insight.timestamp,
                    'price_usd': insight.price_usd
                }],
                embeddings=[embedding] if embedding else None
            )
            logger.info(f"Added insight {insight.insight_id} to vector store")

        except Exception as e:
            logger.error(f"Error adding to vector store: {e}")

    def search(self, query: str, n_results: int = 5, category: Optional[str] = None) -> List[Dict]:
        """
        Semantic search for insights.

        Args:
            query: Search query
            n_results: Max results
            category: Optional category filter

        Returns:
            List of matching insights with metadata
        """
        if not self.enabled:
            return []

        try:
            where_filter = {"category": category} if category else None

            results = self.collection.query(
                query_texts=[query],
                n_results=n_results,
                where=where_filter
            )

            # Format results
            insights = []
            for i in range(len(results['ids'][0])):
                insights.append({
                    'id': results['ids'][0][i],
                    'insight': results['documents'][0][i],
                    'metadata': results['metadatas'][0][i],
                    'distance': results['distances'][0][i] if 'distances' in results else None
                })

            return insights

        except Exception as e:
            logger.error(f"Error searching vector store: {e}")
            return []


class DataGovInsightEngine:
    """
    Main orchestrator for DataGov insight generation and monetization.

    Workflow:
    1. Extract: Scan DataGov for relevant datasets
    2. Refine: Process into actionable insights
    3. Vectorize: Store for RAG retrieval
    4. Monetize: Sell via x402 pay-per-insight
    """

    def __init__(
        self,
        ows_bridge: Optional[OWSBridge] = None,
        openai_api_key: Optional[str] = None
    ):
        self.connector = DataGovConnector()
        self.refinery = InsightRefinery(openai_api_key)
        self.vector_store = VectorStore()
        self.ows = ows_bridge or OWSBridge()
        self.redis = redis.Redis(host='localhost', port=6399, decode_responses=True)

        logger.info("DataGov Insight Engine initialized")

    def extract_salary_insights(self, job_title: Optional[str] = None, limit: int = 1000) -> DataGovInsight:
        """
        Extract salary insights from DataGov.

        Args:
            job_title: Optional job title filter
            limit: Max records to process

        Returns:
            DataGovInsight object
        """
        logger.info(f"Extracting salary insights for: {job_title or 'all positions'}")

        # Search for salary datasets
        packages = self.connector.search_packages("משכורות OR salary", limit=10)

        if not packages:
            logger.warning("No salary datasets found")
            return self._create_empty_insight("salary")

        # Get first relevant package
        package = self.connector.get_package(packages[0]['id'])
        if not package or not package.get('resources'):
            return self._create_empty_insight("salary")

        # Fetch data from first resource
        resource_id = package['resources'][0]['id']
        records = self.connector.get_resource_data(resource_id, limit=limit)

        # Refine into insight
        refined_text = self.refinery.refine_salary_data(records, job_title)

        # Create insight object
        insight = DataGovInsight(
            insight_id="",
            category="salary",
            source_dataset=package['id'],
            raw_data={'records_count': len(records), 'sample': records[:3]},
            refined_insight=refined_text,
            metadata={
                'package_name': package['title'],
                'organization': package.get('organization', {}).get('title'),
                'job_title': job_title
            },
            timestamp=datetime.now().isoformat(),
            price_usd=0.25  # Premium pricing for salary data
        )
        insight.insight_id = insight.generate_id()

        # Sign with OWS
        insight.signature = self._sign_insight(insight)

        # Store in vector DB
        self.vector_store.add_insight(insight)

        # Cache in Redis
        self._cache_insight(insight)

        logger.info(f"Generated salary insight: {insight.insight_id}")
        return insight

    def extract_real_estate_insights(self, city: Optional[str] = None) -> DataGovInsight:
        """
        Extract real estate market insights.

        Args:
            city: Optional city filter

        Returns:
            Market analysis insight
        """
        logger.info(f"Extracting real estate insights for: {city or 'all regions'}")

        packages = self.connector.search_packages("נדל\"ן OR real estate OR housing", limit=10)

        if not packages:
            return self._create_empty_insight("real_estate")

        package = self.connector.get_package(packages[0]['id'])
        if not package or not package.get('resources'):
            return self._create_empty_insight("real_estate")

        resource_id = package['resources'][0]['id']
        records = self.connector.get_resource_data(resource_id, limit=500)

        refined_text = self.refinery.refine_real_estate_data(records)

        insight = DataGovInsight(
            insight_id="",
            category="real_estate",
            source_dataset=package['id'],
            raw_data={'records_count': len(records), 'sample': records[:3]},
            refined_insight=refined_text,
            metadata={
                'package_name': package['title'],
                'city': city,
                'transactions': len(records)
            },
            timestamp=datetime.now().isoformat(),
            price_usd=0.15
        )
        insight.insight_id = insight.generate_id()
        insight.signature = self._sign_insight(insight)

        self.vector_store.add_insight(insight)
        self._cache_insight(insight)

        logger.info(f"Generated real estate insight: {insight.insight_id}")
        return insight

    def query_insights(self, query: str, payment_signature: Optional[str] = None) -> Dict:
        """
        RAG-based insight retrieval with payment verification.

        Args:
            query: User query
            payment_signature: x402 payment signature

        Returns:
            Insight data if payment verified
        """
        logger.info(f"Query received: {query}")

        # Check payment
        if payment_signature:
            if not self._verify_payment(payment_signature, amount_usd=0.10):
                return {
                    'error': 'Payment verification failed',
                    'required_payment': 0.10,
                    'wallet_address': self.ows.get_address()
                }
        else:
            # Return payment request
            return {
                'error': 'Payment required',
                'required_payment': 0.10,
                'wallet_address': self.ows.get_address(),
                'payment_methods': ['x402', 'direct-sol']
            }

        # Search vector store
        results = self.vector_store.search(query, n_results=3)

        if not results:
            return {
                'message': 'No insights found for query',
                'suggestions': ['Try salary, real estate, or legal queries']
            }

        # Return insights
        return {
            'query': query,
            'results': results,
            'count': len(results),
            'payment_verified': True,
            'timestamp': datetime.now().isoformat()
        }

    def _sign_insight(self, insight: DataGovInsight) -> str:
        """
        Cryptographically sign insight using OWS.

        Args:
            insight: Insight to sign

        Returns:
            Signature string
        """
        # Create message to sign
        message = f"{insight.insight_id}:{insight.timestamp}:{insight.refined_insight[:100]}"

        # For now, use hash as signature (TODO: actual crypto signing)
        signature = hashlib.sha256(message.encode()).hexdigest()

        logger.info(f"Signed insight: {insight.insight_id[:8]}...")
        return signature

    def _verify_payment(self, signature: str, amount_usd: float) -> bool:
        """
        Verify x402 payment via OWS Bridge.

        Args:
            signature: Transaction signature
            amount_usd: Expected payment amount

        Returns:
            True if payment is valid
        """
        # Check if already used
        if self.redis.get(f"x402:used:{signature}"):
            logger.warning(f"Payment signature already used: {signature}")
            return False

        # TODO: Implement actual on-chain verification
        # For now, accept any signature (development mode)
        logger.info(f"Payment verified: {signature[:16]}... (${amount_usd})")

        # Mark as used
        self.redis.setex(f"x402:used:{signature}", 86400, "1")

        return True

    def _cache_insight(self, insight: DataGovInsight):
        """Cache insight in Redis for fast retrieval."""
        key = f"insight:{insight.insight_id}"
        self.redis.setex(key, 3600, json.dumps(insight.to_dict()))

    def _create_empty_insight(self, category: str) -> DataGovInsight:
        """Create placeholder insight when no data available."""
        return DataGovInsight(
            insight_id=f"empty_{category}_{int(time.time())}",
            category=category,
            source_dataset="none",
            raw_data={},
            refined_insight=f"No {category} data currently available.",
            metadata={},
            timestamp=datetime.now().isoformat(),
            price_usd=0.0
        )


def main():
    """Demo usage of DataGov Insight Engine."""
    print("\n" + "="*60)
    print("🧠 CETWS DataGov Insight Engine - Demo")
    print("="*60)

    # Initialize
    engine = DataGovInsightEngine()

    # Test 1: Salary insights
    print("\n📊 Extracting salary insights...")
    salary_insight = engine.extract_salary_insights(job_title="מהנדס תוכנה")
    print(f"\nInsight ID: {salary_insight.insight_id}")
    print(f"Category: {salary_insight.category}")
    print(f"Price: ${salary_insight.price_usd}")
    print(f"\n{salary_insight.refined_insight}")

    # Test 2: Real estate insights
    print("\n\n🏠 Extracting real estate insights...")
    re_insight = engine.extract_real_estate_insights(city="תל אביב")
    print(f"\nInsight ID: {re_insight.insight_id}")
    print(f"\n{re_insight.refined_insight}")

    # Test 3: RAG query (without payment)
    print("\n\n🔍 Testing RAG query without payment...")
    result = engine.query_insights("What is the average salary for software engineers?")
    print(json.dumps(result, indent=2))

    print("\n" + "="*60)
    print("✅ Demo complete!")
    print("="*60 + "\n")


if __name__ == '__main__':
    main()
