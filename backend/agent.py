"""
LangGraph Agent for Item Code Generation with Thinking Steps and Remarks.

This module implements the agentic pipeline that:
1. Classifies product descriptions to appropriate category
2. Invokes the relevant category tool for format rules
3. Generates the item code using Gemini
4. Provides remarks about missing criteria
5. Supports chat for general questions
"""

import os
import time
from typing import TypedDict, Dict, Any, List
from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, START, END

# Load environment variables
load_dotenv()

# Import generic tool and KB
from backend.category_tool import GenericCategoryTool
from backend.knowledge_base import get_knowledge_base

# Initialize KB
kb = get_knowledge_base()

# Define Category Descriptions for Prompt & Tools
CATEGORY_DESCRIPTIONS = {
    "oem_spare_parts": "Machine-Specific Spares sourced directly from manufacturers: AFA, IMA, ACMA, Fuso, Hassia, Twinkle, Atlas Copco, ADCO, Altamat, E-Pack, Ema Scale, ICEM, Komatsu, Hara, Harrison, Impa, Little David, Marden Edward, Olympia, PFM, Rollertainer, Rovema, SIG, Simionato, TAM, TME, Uni Pack, VBU.",
    "branded_products": "Standard Branded Components: Pneumatics and fittings specifically from FESTO, SMC, or LEGRIS. Includes Original, 3rd Party, or Reworked items.",
    "bearings": "Bearings & Linear Motion: Linear guideways (blocks, rails, sets), ball bearings, roller bearings, sleeve bearings, pillow blocks, flange units.",
    "belts": "Belts & Conveyor: Timing belts (T, AT, Metric profiles), transmission belts, conveyor belts, V-belts, poly cords.",
    "power_transmission": "Mechanical Transmission: Couplings (Jaw, Tyre, HRC, Spacer), chains, sprockets, gears, pulleys, taper bushes.",
    "seals": "Seals & O-Rings: Rotary shaft oil seals (Double Lip, Double Flanged), O-rings, gaskets, mechanical seals, hydraulic seals.",
    "tool_spares": "Tool Maintenance parts: Spares for hand tools (Drills, Grinders, Hammers, Spanners, Vices, Chisels) and workshop equipment (Welding plants).",
    "building_fixtures": "Facility Hardware: Plumbing fixtures (taps, valves, sinks), door hardware (locks, hinges, closers, handles), sanitary fittings.",
    "electrical": "Switchgear & Isolation: Emergency switches, isolators, switch disconnectors, load break switches. (Excludes generic electronics).",
    "lights": "Lighting & Indication: LED bulbs, flood lights, high bay lights, street lights, panel lights, strip lights, flashlights, hazardous area lights, tower lights.",
    "power_distribution": "Power Protection: Circuit breakers (MCB, MCCB), contactors, fuses, relays, distribution boards, motor starters, surge protectors (SPD), power supplies (PSU), UPS.",
    "control_automation": "Automation & Control: PLCs (Siemens), I/O modules, HMIs, Drives (VFD, Servo), Sensors (Proximity, Photoelectric, Laser, Temp, Pressure), Encoders, Safety relays, Limit switches.",
    "materials": "Raw Materials & Profiles: Extruded/Rolled items - Angle iron, Flat bar, Box bar, C-Channel, Hoop iron, Key bar, Solid Rods, Shafts, Square bars, Thread bars using Steel, Aluminum, Copper, Plastic.",
    "miscellaneous": "Catch-all for VALID Engineering Parts that do NOT fit any other category. Use strictly as last resort.",
}

# Populate TOOLS dynamically
TOOLS = {}
for category in kb.CATEGORY_TO_FILENAME:
    # Use description if available, else generic
    desc = CATEGORY_DESCRIPTIONS.get(category, f"Tool for {category}")
    TOOLS[category] = GenericCategoryTool(name=category, section_name=category, description=desc)

# Ensure miscellaneous exists
if "miscellaneous" not in TOOLS:
    TOOLS["miscellaneous"] = GenericCategoryTool(name="miscellaneous", section_name="miscellaneous")


class ThinkingStep(TypedDict):
    """A step in the agent's thinking process."""
    step_number: int
    step_name: str
    tool_used: str
    input_data: str
    output_data: str
    duration_ms: int
    status: str


class AgentState(TypedDict):
    """State for the item code generation agent."""
    product_description: str
    detected_category: str
    tool_output: Dict[str, Any]
    item_code: str
    item_description: str
    confidence: float
    error: str
    thinking_steps: List[ThinkingStep]
    remarks: str
    missing_info: List[str]
    source_document: str
    retrieved_context: str





def get_llm():
    """Get the AI LLM instance."""
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("GOOGLE_API_KEY not found in environment variables")
    return ChatGoogleGenerativeAI(
        model="gemini-2.5-pro",
        google_api_key=api_key,
        temperature=0.1,
    )


def classify_product(state: AgentState) -> AgentState:
    # ... (code omitted for brevity, keeping existing logic) ...
    """
    Classify the product description to determine the appropriate category.
    
    Uses comprehensive context from the Item Code Guide document to ensure
    accurate classification and avoid defaulting to miscellaneous.
    """
    start_time = time.time()
    
    llm = get_llm()
    kb = get_knowledge_base()
    
    # Get category summaries from knowledge base for better context
    category_context = kb.get_category_summary()
    
    # Build detailed category descriptions with keywords and examples
    # Build detailed category descriptions dynamically
    categories_text = ""
    for idx, (cat, desc) in enumerate(CATEGORY_DESCRIPTIONS.items(), 1):
        categories_text += f"{idx}. {cat.upper()}: {desc}\n"

    categories_detail = f"""
=== CATEGORY CLASSIFICATION GUIDE ===

{categories_text}
"""
    
    valid_cats_list = ", ".join(list(CATEGORY_DESCRIPTIONS.keys()) + ["unknown"])

    system_prompt = f"""You are an expert industrial product classifier for Dilmah Engineering.
Your job is to ACCURATELY classify products into the correct category.

DOMAIN: INDUSTRIAL ENGINEERING SPARE PARTS ONLY.
Non-engineering items (household, furniture, food, consumer goods) MUST be rejected.

{categories_detail}

CLASSIFICATION RULES (FOLLOW STRICTLY):
1. Look for brand names first.
2. Check description against category definitions.
3. DOMAIN CHECK: If the item is a household object, generic consumer good, or NOT a machine spare part -> respond "unknown".
4. MISCELLANEOUS: Use ONLY for valid engineering parts that don't fit other categories.
5. If unsure -> "unknown".

RAG SUGGESTION HANDLING:
The system may provide a "SUGGESTED CATEGORY (from vector search)".
- This suggestion is based on semantic similarity and is usually correct.
- You should PRIORITIZE this suggestion.
- Only reject it if the product description CLEARLY contradicts the category definition.
- If the suggestion is valid for the item, USE IT.

IMPORTANT: Only respond with ONE category name from this list:
{valid_cats_list}

Respond with ONLY the category name, nothing else."""
    
    # Check if category is already manually provided (Interactive Override)
    if state.get("detected_category") and state["detected_category"] not in ["", "unknown"]:
         # Add a dummy step to record the manual selection
         state["thinking_steps"].append({
             "step_number": 1,
             "step_name": "Category Classification",
             "tool_used": "User Override",
             "input_data": "User manually selected category",
             "output_data": f"Skipping AI classification. Using: {state['detected_category']}",
             "duration_ms": 0,
             "status": "completed"
         })
         return state
    
    # RAG: Find best category using embeddings
    rag_category = kb.find_best_category(state['product_description'])
    rag_context = ""
    if rag_category:
        rag_context = f"\nSUGGESTED CATEGORY (from vector search): {rag_category}\n"
        
        # Add RAG step for observability
        state["thinking_steps"].append({
            "step_number": 1,
            "step_name": "RAG Classification",
            "tool_used": "Vector Search",
            "input_data": f"Query: {state['product_description']}",
            "output_data": f"Best Match: {rag_category}",
            "duration_ms": 0,
            "status": "completed"
        })

    messages = [
        SystemMessage(content=system_prompt + rag_context),
        HumanMessage(content=f"Classify this product: {state['product_description']}")
    ]
    
    step: ThinkingStep = {
        "step_number": 2,
        "step_name": "Category Classification",
        "tool_used": "AI LLM",
        "input_data": f"Analyzing: \"{state['product_description'][:100]}...\"",
        "output_data": "",
        "duration_ms": 0,
        "status": "running"
    }
    
    try:
        print(f"Invoking LLM for classification...")
        t0 = time.time()
        response = llm.invoke(messages)
        print(f"LLM Response received in {time.time() - t0:.2f}s")
        
        # Handle potential list output from newer Gemini models
        content = response.content
        if isinstance(content, list):
            content = "".join([str(item) for item in content])
            
        print(f"LLM Output (Classification):\n{content}\n")
        category = content.strip().lower().replace(" ", "_")
        
        # Validate category
        valid_categories = list(TOOLS.keys())
        if category not in valid_categories:
            # Try to extract valid category from response
            for valid_cat in valid_categories:
                if valid_cat in category:
                    category = valid_cat
                    break
            else:
                # Fallback to RAG result if LLM is unsure but RAG was confident
                if rag_category:
                     category = rag_category
                     step["output_data"] += f" (Fallback to RAG: {rag_category})"
                else:
                    category = "unknown"
        
        state["detected_category"] = category
        step["output_data"] = f"Detected category: {category}"
        step["status"] = "completed"
    except Exception as e:
        state["error"] = f"Classification error: {str(e)}"
        state["detected_category"] = "unknown"
        step["output_data"] = f"Error: {str(e)[:100]}"
        step["status"] = "error"
    
    step["duration_ms"] = int((time.time() - start_time) * 1000)
    state["thinking_steps"].append(step)
    
    return state


def invoke_tool(state: AgentState) -> AgentState:
    """Invoke the appropriate category tool to get format rules and examples."""
    start_time = time.time()
    
    category = state.get("detected_category", "miscellaneous")
    tool = TOOLS.get(category, TOOLS["miscellaneous"])
    
    step: ThinkingStep = {
        "step_number": 2,
        "step_name": "Knowledge Retrieval",
        "tool_used": f"{category} Tool",
        "input_data": f"Loading format rules for {category}",
        "output_data": "",
        "duration_ms": 0,
        "status": "running"
    }
    
    try:
        kb = get_knowledge_base()
        state["source_document"] = kb.get_source_file(category)
        
        state["tool_output"] = tool.invoke(state["product_description"])
        state["retrieved_context"] = state["tool_output"].get("format_rules", "")
        
        examples = state["tool_output"].get("examples", [])
        step["output_data"] = f"Retrieved {len(examples)} examples and format rules from knowledge base"
        step["status"] = "completed"
    except Exception as e:
        state["error"] = f"Tool invocation error: {str(e)}"
        state["tool_output"] = {}
        step["output_data"] = f"Error: {str(e)[:100]}"
        step["status"] = "error"
    
    step["duration_ms"] = int((time.time() - start_time) * 1000)
    state["thinking_steps"].append(step)
    
    return state


def generate_code(state: AgentState) -> AgentState:
    """Generate the item code using Gemini based on tool output."""
    start_time = time.time()
    
    llm = get_llm()
    tool_output = state.get("tool_output", {})
    
    step: ThinkingStep = {
        "step_number": 3,
        "step_name": "Code Generation",
        "tool_used": "AI LLM",
        "input_data": "Generating item code based on format rules",
        "output_data": "",
        "duration_ms": 0,
        "status": "running"
    }
    
    kb = get_knowledge_base()
    refer_content = kb.get_refer_content()
    
    system_prompt = f"""You are an expert at generating item codes for industrial products.
    
    CRITICAL INSTRUCTION - TABLE LOOKUP:
    The "FORMAT RULES" section below contains tables mapping Descriptions to Item Codes.
    1. SEARCH the entire text for the EXACT product description.
    2. If found (e.g. "KIT OF GASKETS D 45/30 SB 10" -> "1FKLI..."), USE THAT CODE EXACTLY.
    3. Do NOT generate a new code if a table entry exists.
    
    UNIVERSAL LOGIC & STANDARDS:
    {refer_content}

    FORMAT RULES & TABLES:
    {tool_output.get('format_rules', 'No specific format rules available.')}
    
    EXAMPLES (follow these patterns exactly):
    {chr(10).join([f"- Code: {ex['item_code']} → Description: {ex['description']}" for ex in tool_output.get('examples', [])])}
    
    ADDITIONAL CONTEXT:
    {tool_output.get('section_content', '')[:2000]}

Based on the product description, generate:
1. The item code following the exact format
2. The item description following the naming conventions
3. Any missing information that would improve the accuracy
4. Criteria that could be included for better specificity

Respond in this EXACT format:
ITEM_CODE: [generated code]
ITEM_DESCRIPTION: [generated description]
CONFIDENCE: [0.0-1.0 score for how confident you are]
MISSING_INFO: [comma-separated list of information not provided but recommended]
REMARKS: [brief note about the generation, assumptions made, or suggestions]

Be precise and follow the format rules exactly.
"""
    
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"Generate item code for: {state['product_description']}")
    ]
    
    try:
        response = llm.invoke(messages)
        content = response.content
        
        # Handle potential list output from newer Gemini models
        if isinstance(content, list):
            content = "".join([str(item) for item in content])
        
        print(f"LLM Output (Generation):\n{content}\n")
        lines = content.strip().split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith("ITEM_CODE:"):
                state["item_code"] = line.replace("ITEM_CODE:", "").strip()
            elif line.startswith("ITEM_DESCRIPTION:"):
                state["item_description"] = line.replace("ITEM_DESCRIPTION:", "").strip()
            elif line.startswith("CONFIDENCE:"):
                try:
                    state["confidence"] = float(line.replace("CONFIDENCE:", "").strip())
                except:
                    state["confidence"] = 0.5
            elif line.startswith("MISSING_INFO:"):
                missing = line.replace("MISSING_INFO:", "").strip()
                state["missing_info"] = [m.strip() for m in missing.split(",") if m.strip() and m.strip().lower() != "none"]
            elif line.startswith("REMARKS:"):
                state["remarks"] = line.replace("REMARKS:", "").strip()
        
        if state.get("item_code"):
            step["output_data"] = f"Generated: {state['item_code']}"
            step["status"] = "completed"
        else:
            state["item_code"] = "GENERATION_FAILED"
            state["error"] = "Failed to generate item code"
            step["output_data"] = "Failed to parse response"
            step["status"] = "error"
            
    except Exception as e:
        state["error"] = f"Code generation error: {str(e)}"
        state["item_code"] = "ERROR"
        state["item_description"] = str(e)
        state["confidence"] = 0.0
        step["output_data"] = f"Error: {str(e)[:100]}"
        step["status"] = "error"
    
    step["duration_ms"] = int((time.time() - start_time) * 1000)
    state["thinking_steps"].append(step)
    
    return state


def should_continue(state: AgentState) -> str:
    """Determine if we should continue to tool invocation."""
    if state["detected_category"] == "unknown":
        return END
    return "invoke_tool"


def build_agent():
    """Build and return the LangGraph agent."""
    workflow = StateGraph(AgentState)
    
    workflow.add_node("classify", classify_product) #agent 1
    workflow.add_node("invoke_tool", invoke_tool) #agent 2
    workflow.add_node("generate", generate_code) #agent 3
    
    workflow.add_edge(START, "classify")
    
    workflow.add_conditional_edges(
        "classify",
        should_continue,
        {
            END: END,
            "invoke_tool": "invoke_tool"
        }
    )
    
    workflow.add_edge("invoke_tool", "generate")
    workflow.add_edge("generate", END)
    
    return workflow.compile()


_agent = None




############################################# below for memory #########################

def get_agent():
    """Get or create the agent singleton."""
    global _agent
    if _agent is None:
        _agent = build_agent()
    return _agent


from backend.memory import get_memory_agent

def generate_item_code(product_description: str, category: str = None) -> Dict[str, Any]:
    """
    Generate an item code from a product description.
    
    Args:
        product_description: The description of the product
        category: Optional manual category override
        
    Returns dictionary with item_code, item_description, category, confidence,
    thinking_steps, remarks, missing_info, and error.
    """
    # 1. Check Memory Cache first
    mem = get_memory_agent()
    cached_code = mem.find_match(product_description)
    
    if cached_code:
        return {
            "item_code": cached_code,
            "item_description": product_description.upper(), # Best guess, or store desc in memory too?
            "category": "memory_cache",
            "confidence": 1.0,
            "thinking_steps": [],
            "remarks": "Retrieved from Memory Cache (Exact Match)",
            "missing_info": [],
            "source_document": "Memory Cache",
            "retrieved_context": "",
            "error": None
        }

    agent = get_agent()
    
    initial_state: AgentState = {
        "product_description": product_description,
        "detected_category": category if category else "",
        "tool_output": {},
        "item_code": "",
        "item_description": "",
        "confidence": 0.0,
        "error": "",
        "thinking_steps": [],
        "remarks": "",
        "missing_info": [],
        "source_document": "N/A",  # Initialize defaults
        "retrieved_context": ""
    }
    
    result = agent.invoke(initial_state)
    
    # Handle unknown category specifically
    if result.get("detected_category") == "unknown":
        result["item_code"] = "UNABLE_TO_CLASSIFY"
        result["error"] = "Could not identify a clear category for this item."
    
    return {
        "item_code": result.get("item_code", ""),
        "item_description": result.get("item_description", ""),
        "category": result.get("detected_category", ""),
        "confidence": result.get("confidence", 0.0),
        "thinking_steps": result.get("thinking_steps", []),
        "remarks": result.get("remarks", ""),
        "missing_info": result.get("missing_info", []),
        "error": result.get("error", ""),
        "source_document": result.get("source_document", "N/A"),
        "retrieved_context": result.get("retrieved_context", ""),
    }


def chat_with_knowledge_base(user_message: str, chat_history: List[Dict[str, str]] = None) -> str:
    """
    Chat with the knowledge base for general questions about item codes.
    
    Args:
        user_message: The user's question
        chat_history: Previous messages in the conversation
        
    Returns:
        The assistant's response
    """
    llm = get_llm()
    kb = get_knowledge_base()
    
    # Get all sections content for context
    all_sections = kb.get_all_sections()
    context = "\n\n".join([f"=== {name} ===\n{content[:1500]}" for name, content in all_sections.items() if name != "full"])
    
    system_prompt = f"""You are a helpful assistant for the Dilmah Engineering Inventory Management System.
You help workers understand item code formats, categorization rules, and general questions about the inventory system.

KNOWLEDGE BASE CONTENT:
{context[:8000]}

Be helpful, concise, and accurate. If you're unsure about something, say so.
Always refer to specific format rules when discussing item codes.
"""
    
    messages = [SystemMessage(content=system_prompt)]
    
    # Add chat history
    if chat_history:
        for msg in chat_history[-10:]:  # Last 10 messages for context
            if msg.get("role") == "user":
                messages.append(HumanMessage(content=msg.get("content", "")))
            else:
                from langchain_core.messages import AIMessage
                messages.append(AIMessage(content=msg.get("content", "")))
    
    messages.append(HumanMessage(content=user_message))
    
    try:
        response = llm.invoke(messages)
        return response.content
    except Exception as e:
        return f"I apologize, but I encountered an error: {str(e)}"


def get_agent_categories() -> List[Dict[str, str]]:
    """Return list of available categories for the UI."""
    cats = []
    # Sort for UI consistency
    sorted_tools = sorted(TOOLS.items(), key=lambda x: x[0])
    
    for name, tool in sorted_tools:
        if name == "miscellaneous": continue
        
        # Clean up description
        desc = tool.description.split('\n')[0][:100]
        if len(tool.description) > 100:
            desc += "..."
            
        cats.append({
            "name": name,
            "description": desc
        })
    
    # Add miscellaneous at the end
    if "miscellaneous" in TOOLS:
        cats.append({
            "name": "miscellaneous",
            "description": TOOLS["miscellaneous"].description.split('\n')[0]
        })
        
    return cats


def classify_only(description: str) -> Dict[str, Any]:
    """Classify the product without generating code."""
    # 1. Check Memory Cache first
    mem = get_memory_agent()
    cached_code = mem.find_match(description)
    if cached_code:
        return {
            "category": "memory_cache",
            "item_code": cached_code,
            "confidence": 1.0,
            "thinking_steps": []
        }

    initial_state: AgentState = {
        "product_description": description,
        "detected_category": "",
        "tool_output": {},
        "item_code": "",
        "item_description": "",
        "confidence": 0.0,
        "error": "",
        "thinking_steps": [],
        "remarks": "",
        "missing_info": [],
        "source_document": "",
        "retrieved_context": ""
    }
    
    try:
        final_state = classify_product(initial_state)
        return {
            "category": final_state.get("detected_category", "unknown"),
            "thinking_steps": final_state.get("thinking_steps", []),
            "error": final_state.get("error")
        }
    except Exception as e:
        return {"category": "unknown", "error": str(e)}
