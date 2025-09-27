import graphviz
import json

def generate_two_tier_dot_code():
    """
    Generates the DOT language code for the two-tiered AI strategy diagram.
    """
    # --- Create a new directed graph ---
    dot = graphviz.Digraph(
        'TwoTieredAIStrategy',
        comment='Figure 3.2: The Two-Tiered AI Strategy for Dynamic Enrichment'
    )
    
    # --- Graph Attributes for a professional look ---
    dot.attr(
        rankdir='TB',  # Top to Bottom layout
        bgcolor='transparent',
        label='Figure 3.2: The Two-Tiered AI Strategy for Dynamic Enrichment',
        fontname='Helvetica, Arial, sans-serif',
        fontsize='16',
        fontcolor='#34495e'
    )
    
    # --- Node Attributes ---
    dot.attr('node', 
        shape='box', 
        style='rounded,filled', 
        fontname='Helvetica, Arial, sans-serif',
        fontsize='11',
        margin='0.4,0.2'
    )

    # --- Define Nodes with specific styles ---
    dot.node(
        'input', 
        'Extracted Term from OCR\n"E300"',
        fillcolor='#ecf0f1', 
        color='#bdc3c7'
    )

    with dot.subgraph(name='cluster_tier1') as c:
        c.attr(
            label='Tier 1: Semantic Normalization', 
            style='rounded,filled', 
            fillcolor='#eafaf1',
            color='#2ecc71',
            fontname='Helvetica, Arial, sans-serif',
            fontsize='12'
        )
        c.node(
            'canonicalizer', 
            'Canonicalizer AI\n(Fast & Cost-Effective: GPT-3.5-Turbo)',
            shape='Mrecord',
            fillcolor='#ffffff'
        )
    
    dot.node(
        'canonical_name', 
        'Canonical Name\n"Ascorbic Acid"',
        fillcolor='#d6eaf8', 
        color='#3498db',
        shape='ellipse'
    )

    with dot.subgraph(name='cluster_tier2') as c:
        c.attr(
            label='Tier 2: Deep Knowledge Generation', 
            style='rounded,filled', 
            fillcolor='#fef5e7',
            color='#f39c12',
            fontname='Helvetica, Arial, sans-serif',
            fontsize='12'
        )
        c.node(
            'researcher', 
            'Research AI\n(Powerful & Analytical: GPT-4-Turbo)',
            shape='Mrecord',
            fillcolor='#ffffff'
        )

    json_profile_data = {
        "name": "Ascorbic Acid",
        "risk": 1,
        "description": "Also known as Vitamin C...",
        "benefits": ["Antioxidant...", "..."],
        "disadvantages": ["..."],
        "aliases": ["E300", "Vitamin C", "..."]
    }
    json_label = '<<B>Generated JSON Profile</B><BR ALIGN="LEFT"/>' + '<BR ALIGN="LEFT"/>'.join([f'<I>{k}</I>: {v}' for k, v in json_profile_data.items()]) + '<BR ALIGN="LEFT"/>>'
    
    dot.node(
        'output_profile',
        label=json_label,
        shape='record',
        fillcolor='#fdedec',
        color='#e74c3c',
        fontname='Courier New, monospace',
        fontsize='10'
    )
    
    # --- Define Edges to show the flow ---
    dot.edge('input', 'canonicalizer', label='  Prompt: "What is the standard English name?"')
    dot.edge('canonicalizer', 'canonical_name', label='  Output: Plain Text')
    dot.edge('canonical_name', 'researcher', label='  Prompt: "Analyze this food ingredient..."')
    dot.edge('researcher', 'output_profile', label='  Output: Structured JSON')
    
    # --- Print the DOT source code ---
    print("\n--- COPY THE CODE BELOW (Starting from 'digraph') ---")
    print("="*50)
    print(dot.source)
    print("="*50)
    print("--- PASTE IT INTO AN ONLINE GRAPHVIZ EDITOR ---")
    print("\nRecommended online editor: https://dreampuf.github.io/GraphvizOnline/")

if __name__ == "__main__":
    generate_two_tier_dot_code()