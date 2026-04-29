import os
import json
from typing import Dict, Any, Optional, List
from ..utils.logging import get_logger

logger = get_logger(__name__)

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger.warning("OpenAI library not installed. Install with: pip install openai")


class OpenAIService:
    def __init__(self, api_key: Optional[str] = None):
        if not OPENAI_AVAILABLE:
            raise ImportError("OpenAI library is not installed. Install with: pip install openai")
        
        self.api_key = api_key or os.getenv('OPENAI_API_KEY', '')
        if not self.api_key:
            raise ValueError("OpenAI API key is required. Set OPENAI_API_KEY environment variable.")
        
        self.client = OpenAI(api_key=self.api_key)
        
        logger.info("OpenAIService initialized")
    
    def analyze_post_relevance(
        self, 
        post: Dict[str, Any],
        keywords_context: Optional[Dict[str, List[str]]] = None
    ) -> Dict[str, Any]:
        """
        Analyze a Reddit post for relevance to real estate leads.
        
        Returns:
            {
                'relevance_score': float (0-100),
                'relevance_reason': str,
                'intent_analysis': str,
                'entity_analysis': str,
                'location_analysis': str,
                'recommendation': str ('send_dm', 'send_comment', 'not_interesting'),
                'confidence': float (0-1)
            }
        """
        title = post.get('title', '') or ''
        body = post.get('body', '') or ''
        subreddit = post.get('subreddit', '')
        upvotes = post.get('upvotes', 0) or post.get('score', 0) or 0
        num_comments = post.get('num_comments', 0) or post.get('comments', 0) or 0
        
        keywords_info = ""
        if keywords_context:
            keywords_info = f"""
Keywords Context:
- ACTION keywords: {', '.join(keywords_context.get('action', [])[:10])}
- INTENT_PHRASE keywords: {', '.join(keywords_context.get('intent', [])[:10])}
- ENTITY keywords: {', '.join(keywords_context.get('entity', [])[:10])}
- LOCATION keywords: {', '.join(keywords_context.get('location', [])[:10])}
"""
        
        prompt = f"""You are an expert real estate lead qualification system. Analyze this Reddit post to determine if it represents a high-quality lead for real estate services.

Post Details:
- Subreddit: r/{subreddit}
- Title: {title}
- Body: {body[:1000]}
- Engagement: {upvotes} upvotes, {num_comments} comments

{keywords_info}

Analyze this post and provide:
1. **Relevance Score** (0-100): How relevant is this post for real estate services?
   - 80-100: Excellent lead (active buyer/seller, clear intent, good engagement)
   - 60-79: Good lead (strong interest, may need nurturing)
   - 40-59: Moderate lead (some interest, needs qualification)
   - 20-39: Low relevance (minimal interest, unlikely to convert)
   - 0-19: Not relevant (spam, off-topic, or no real estate intent)

2. **Intent Analysis**: What is the user's intent? (buying, selling, renting, seeking advice, etc.)

3. **Entity Analysis**: What real estate entities are mentioned? (house, condo, apartment, agent, etc.)

4. **Location Analysis**: What locations are mentioned? (cities, neighborhoods, regions)

5. **Recommendation**: 
   - "send_dm" if this is an excellent lead worth a direct message
   - "send_comment" if this is a good lead worth a public comment
   - "not_interesting" if this is not a relevant lead

6. **Confidence** (0-1): How confident are you in this analysis?

7. **Relevance Reason**: Brief explanation of why this score was assigned

Respond ONLY with valid JSON in this exact format:
{{
    "relevance_score": <number 0-100>,
    "relevance_reason": "<string>",
    "intent_analysis": "<string>",
    "entity_analysis": "<string>",
    "location_analysis": "<string>",
    "recommendation": "<send_dm|send_comment|not_interesting>",
    "confidence": <number 0-1>
}}"""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert real estate lead qualification system. Always respond with valid JSON only."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=500
            )
            
            content = response.choices[0].message.content.strip()
            
            if content.startswith('```json'):
                content = content.replace('```json', '').replace('```', '').strip()
            elif content.startswith('```'):
                content = content.replace('```', '').strip()
            
            result = json.loads(content)
            
            logger.debug(f"AI analysis for post '{title[:50]}': score={result.get('relevance_score')}, recommendation={result.get('recommendation')}")
            
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse AI response as JSON: {e}")
            logger.error(f"Response content: {content[:200]}")
            return self._default_analysis()
        except Exception as e:
            logger.error(f"Error calling OpenAI API: {str(e)}", exc_info=True)
            return self._default_analysis()
    
    def _default_analysis(self) -> Dict[str, Any]:
        """Return default analysis when AI call fails"""
        return {
            'relevance_score': 0.0,
            'relevance_reason': 'AI analysis failed, using default',
            'intent_analysis': 'Unable to analyze',
            'entity_analysis': 'Unable to analyze',
            'location_analysis': 'Unable to analyze',
            'recommendation': 'not_interesting',
            'confidence': 0.0
        }
    
    def batch_analyze_posts(
        self,
        posts: List[Dict[str, Any]],
        keywords_context: Optional[Dict[str, List[str]]] = None,
        batch_size: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Analyze multiple posts in batches to respect rate limits.
        """
        results = []
        
        for i in range(0, len(posts), batch_size):
            batch = posts[i:i + batch_size]
            logger.info(f"Analyzing batch {i//batch_size + 1}/{(len(posts) + batch_size - 1)//batch_size} ({len(batch)} posts)")
            
            for post in batch:
                try:
                    analysis = self.analyze_post_relevance(post, keywords_context)
                    results.append({
                        'post': post,
                        'analysis': analysis
                    })
                except Exception as e:
                    logger.error(f"Error analyzing post {post.get('title', 'unknown')[:50]}: {str(e)}")
                    results.append({
                        'post': post,
                        'analysis': self._default_analysis()
                    })
        
        return results
    
    def generate_reply(
        self,
        post_title: str,
        post_body: str,
        classification_type: str,
        subreddit: str = '',
        additional_context: Optional[str] = None,
        custom_prompts: Optional[Dict[str, str]] = None
    ) -> str:
        """
        Generate a personalized DM or comment reply for a Reddit post.
        
        Args:
            post_title: The title of the Reddit post
            post_body: The body/content of the Reddit post
            classification_type: 'send_dm' or 'send_comment'
            subreddit: The subreddit name (optional)
            additional_context: Any additional context to include (optional)
            custom_prompts: Optional dict with 'system' and 'user' prompt overrides
        
        Returns:
            Generated reply text
        """
        if custom_prompts:
            system_prompt = custom_prompts.get('system', '')
            user_prompt_template = custom_prompts.get('user', '')
        else:
            if classification_type == 'send_dm':
                system_prompt = """You are a professional real estate agent assistant. Generate friendly, helpful, and non-salesy direct messages (DMs) for Reddit users who have posted about real estate topics. The message should be:
- Personal and genuine
- Offer value without being pushy
- Invite conversation naturally
- Keep it under 4-5 sentences
- Start with a friendly greeting
- Reference their specific post
- Offer to help without being salesy"""
                
                user_prompt_template = """Generate a direct message (DM) for this Reddit post:

Subreddit: r/{subreddit}
Title: {post_title}
Content: {post_body}

{additional_context}

Create a friendly, helpful DM that:
1. Acknowledges their specific post
2. Shows genuine interest in helping
3. Offers to chat without being pushy
4. Keeps it concise and personal

Generate the DM text only (no explanations, no quotes, just the message):"""
            
            elif classification_type == 'send_comment':
                system_prompt = """You are a professional real estate agent assistant. Generate helpful, engaging public comments for Reddit posts about real estate. The comment should be:
- Helpful and informative
- Add value to the discussion
- Professional but friendly
- Keep it under 3-4 sentences
- Not overly promotional
- Invite further conversation naturally"""
                
                user_prompt_template = """Generate a public comment for this Reddit post:

Subreddit: r/{subreddit}
Title: {post_title}
Content: {post_body}

{additional_context}

Create a helpful, engaging comment that:
1. Acknowledges their question/situation
2. Provides useful information or perspective
3. Invites further discussion if helpful
4. Keeps it concise and valuable

Generate the comment text only (no explanations, no quotes, just the comment):"""
            
            else:
                return "Invalid classification type for reply generation."
        
        user_prompt = user_prompt_template.format(
            subreddit=subreddit,
            post_title=post_title,
            post_body=post_body[:800],
            additional_context=additional_context or ''
        )
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
                max_tokens=300
            )
            
            reply = response.choices[0].message.content.strip()
            
            if reply.startswith('"') and reply.endswith('"'):
                reply = reply[1:-1]
            if reply.startswith("'") and reply.endswith("'"):
                reply = reply[1:-1]
            
            logger.debug(f"Generated {classification_type} reply for post '{post_title[:50]}'")
            return reply
            
        except Exception as e:
            logger.error(f"Error generating reply: {str(e)}", exc_info=True)
            if classification_type == 'send_dm':
                return f"Hi there! I saw your post about \"{post_title[:60]}\" and thought I might be able to help. Would you be open to a quick chat?"
            else:
                return f"Great question! Based on what you're describing, I'd be happy to share some thoughts. Feel free to reach out if you'd like to discuss further."

