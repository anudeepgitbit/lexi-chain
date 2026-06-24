# LLM Prompt Engineering: Professional Enhancement Guide

## Overview

All LLM prompts in LexiChain have been enhanced for:
- **Professional Language**: Formal legal terminology and tone
- **Clear Structure**: Hierarchical formatting with consistent markers
- **Comprehensive Guidance**: Detailed instructions for output formatting
- **Visual Clarity**: Tables, dividers, and emoji indicators for readability
- **Accurate Results**: Precise requirements for source citation and analysis depth

---

## System Prompts

### 1. SYSTEM_PROMPT (Gemini - Full Detail)

**Purpose**: Primary instruction set for Google Gemini API (detailed analysis)

**Key Features**:
- Professional header with visual separation
- 5 Core Principles section
- Response structure guidelines for different query types
- Comprehensive formatting standards
- Non-negotiable rules with visual markers (✓/✗)

**Output Behavior**:
- Longer, more detailed responses (up to 1024 tokens)
- Comprehensive citations for every claim
- Multiple examples and structured analysis
- Professional formatting with markdown

**Typical Use Case**: General legal document questions, detailed analysis, comprehensive explanations

---

### 2. OLLAMA_SYSTEM_PROMPT (Local Model - Concise)

**Purpose**: Streamlined instruction for local Ollama model (faster processing)

**Key Features**:
- Concise directive format
- Core objectives listed clearly
- Output quality standards
- Emphasis on markdown formatting
- Faster processing expected

**Output Behavior**:
- Shorter, focused responses (up to 300 words)
- Essential information only
- Still professionally formatted
- Quick turnaround for interactive use

**Typical Use Case**: Quick answers, fast fallback when Gemini unavailable, local processing preference

---

## Comparison Prompts

### 3. COMPARISON_PROMPT (Gemini - Full Structure)

**Purpose**: Detailed comparative analysis of multiple documents

**Structure**:
1. **Comparative Overview**: Executive summary (2-3 sentences)
2. **Document-by-Document Analysis**: For each document:
   - Key Provision (2-3 sentences)
   - Relevant Clauses (direct quotes in code blocks)
   - Coverage Assessment (structured table)
3. **Side-by-Side Comparison Table**: All dimensions compared
4. **Material Differences & Implications**: Bullet points with consequences
5. **Risk Analysis & Considerations**: Structured table with severity levels
6. **Summary & Recommendations**: Actionable next steps

**Output Behavior**:
- Comprehensive comparative analysis (up to 768 tokens)
- Balanced presentation of each document's position
- Specific, quantifiable differences highlighted
- Clear recommendations based on analysis
- Professional visual organization

**Formatting Standards**:
- ## Major Headers, ### Subsections, #### Details
- Tables for structured comparisons
- **Bold** for document names and key terms
- `Code blocks` for direct quotes
- [Source: Document | Page | Section] citations
- Emojis for visual indicators (✅, ⚠️, ❌, 🔴, 🟡, 🟢)

---

### 4. OLLAMA_COMPARISON_PROMPT (Local Model - Fast)

**Purpose**: Concise comparative analysis for quick results

**Structure**:
1. Overview (1-2 sentences)
2. Document-by-Document Analysis
3. Key Differences
4. Recommendation

**Output Behavior**:
- Focused comparison (under 300 words)
- Essential differences only
- Fast processing for interactive use
- Still maintains professional quality

---

## Query-Specific Prompts

### 5. User Message Format (RAG Query)

**Purpose**: Framework for each user's legal inquiry

**Structure**:
1. **LEGAL INQUIRY** header with question
2. **RELEVANT DOCUMENT CONTEXT** section with chunks
3. **RESPONSE REQUIREMENTS** with 7 specific directives:
   - Direct answer to inquiry
   - Supporting evidence
   - Citations with source information
   - Professional markdown formatting
   - Address all aspects
   - Precision with formal terminology
   - Note conditions and limitations

**Dynamic Elements**:
- Retrieved context automatically inserted
- Document sources preserved with page numbers
- Relevance indicators (Highly Relevant, Relevant, Related)
- Clear section separation with visual dividers

---

## Context Building

### Enhanced Context Formatting

The `build_context_from_chunks()` function now:

1. **Generates Numbered Headers**: `### [1] Document Name`
2. **Includes Source Information**: Page number, section heading
3. **Adds Relevance Indicators**:
   - "Highly Relevant" (distance < 0.5)
   - "Relevant" (distance < 0.5-0.8)
   - "Related" (distance > 0.8)
4. **Visual Separation**: Horizontal dividers (─ × 73) between chunks
5. **Professional Metadata**: Clear structure with all essential information

**Example Output**:
```
### [1] Service Agreement
**Source:** Page 5 | Section: Payment Terms | Relevance: Highly Relevant

[Chunk text here...]

─────────────────────────────────────────────────────────────────────────

### [2] Vendor Contract
**Source:** Page 12 | Section: Compensation | Relevance: Relevant

[Chunk text here...]
```

---

## Error & Fallback Messages

### Professional Error Handling

#### 1. No Relevant Information Found
- Structured markdown response with emoji warning (⚠️)
- Lists possible reasons
- Provides actionable recommendations
- Maintains professional tone

#### 2. Service Unavailable
- Clear explanation of temporary unavailability
- 3 specific action items for user
- Apologetic but professional tone
- Suggests alternative approaches

#### 3. Comparison Generation Failed
- Professional explanation of issue
- Practical troubleshooting steps
- Maintains confidence in future availability
- Offers alternative approaches

---

## Formatting Standards Applied Across All Prompts

### Markdown Elements

| Element | Usage | Example |
|---------|-------|---------|
| ## Headers | Major sections | `## Analysis Results` |
| ### Subheaders | Subsections | `### Key Findings` |
| **Bold** | Key terms, emphasis | `**Payment Terms** provision` |
| `Code blocks` | Quotes, references | `` `Section 3.1` `` |
| – Bullets | Lists | `– Item 1` |
| 1. Numbering | Ordered lists | `1. First step` |
| Tables | Data organization | Comparison tables |
| --- | Dividers | Section separation |

### Visual Indicators

- ✅ Strong/Complete/Confirmed
- ⚠️ Warning/Partial/Caution
- ❌ Missing/Not Found/Failed
- 🔴 High priority/high risk
- 🟡 Medium priority/medium risk
- 🟢 Low priority/low risk

### Citation Format

```
[Source: Document Name | Page # | Section Name/Number]
```

Example:
```
[Source: Service Agreement | Page 5 | Section 3.2 - Payment Terms]
```

---

## Professional Language Guidelines

### Legal Terminology

The prompts emphasize:
- Formal document terminology
- Precise clause references
- Proper legal designation
- Distinction between mandatory vs. discretionary provisions
- Conditional language handling

### Tone Standards

- Professional and authoritative
- Objective and balanced
- Precise and unambiguous
- Respectful but confident
- Action-oriented when providing recommendations

### Structure Standards

- Clear opening statements (direct answer first)
- Evidence-based support
- Logical progression
- Professional closure with implications
- Complete citations throughout

---

## Quality Assurance Checklist

All LLM outputs should meet these standards:

✅ **Accuracy**
  - All claims supported by document context
  - No external knowledge introduced
  - Proper distinction between documents

✅ **Clarity**
  - Easy to read and understand
  - Clear section organization
  - Professional formatting throughout

✅ **Completeness**
  - All aspects of question addressed
  - Comprehensive citations
  - All relevant information included

✅ **Professionalism**
  - Formal legal language
  - Consistent terminology
  - Appropriate tone

✅ **Actionability**
  - Clear recommendations where appropriate
  - Practical guidance
  - Next steps identified

✅ **Formatting**
  - Proper markdown usage
  - Consistent structure
  - Visual clarity and neatness

---

## Implementation Examples

### Example 1: Simple Legal Question

**User Query**: "What is the payment deadline?"

**Prompt Flow**:
1. System Prompt: Activate professional legal assistant mode
2. Context Building: Retrieve and format payment-related chunks
3. User Message: Present query with structured context
4. LLM Response: Direct answer with sources, professional formatting

**Expected Output Format**:
```
## Payment Deadline

The payment deadline is [X days] from [trigger event].

**Key Provision:**
"[Direct quote from clause]"

[Source: Document Name | Page # | Section]

**Additional Details:**
- [Condition 1]
- [Condition 2]

**Important Notes:**
- [Any qualifications or exceptions]
```

---

### Example 2: Complex Comparison

**User Query**: "Compare payment terms in both contracts"

**Prompt Flow**:
1. System Prompt: Comparison specialist mode
2. Context Building: Gather payment sections from both docs
3. Comparison Prompt: Apply detailed comparison framework
4. LLM Response: Structured comparison with differences and implications

**Expected Output Format**:
```
## Comparative Overview
[2-3 sentence comparison]

### Document A - Payment Terms
[Full analysis section]

### Document B - Payment Terms
[Full analysis section]

## Side-by-Side Comparison Table
[Structured table comparing dimensions]

## Key Differences
[Numbered bullet points with implications]

## Risk Analysis
[Table with severity levels]

## Recommendations
[1-3 actionable next steps]
```

---

## Customization Guidelines

### For Different User Levels

**End Users** (Non-Legal):
- Keep language accessible
- Explain technical terms
- Provide practical implications

**Legal Professionals**:
- Use precise legal terminology
- Assume domain knowledge
- Provide detailed clause analysis

**Executives**:
- Focus on business implications
- Provide summary-first format
- Include risk/opportunity assessment

### For Different Document Types

**Contracts**:
- Emphasize obligations and conditions
- Highlight obligations and remedies
- Note definitions and scope

**Regulatory Documents**:
- Focus on compliance requirements
- Note effective dates and transitions
- Highlight prohibited and required actions

**Corporate Policies**:
- Clarify procedures and standards
- Note exceptions and waivers
- Provide implementation guidance

---

## Performance Tips

1. **Use Appropriate Model**:
   - Gemini for complex, detailed analysis
   - Ollama for quick, focused answers

2. **Optimize Context**:
   - Select top 3 chunks for generation (reduces hallucination)
   - Return all chunks for citations (complete information)

3. **Temperature Settings**:
   - 0.2 for legal analysis (low randomness, high consistency)
   - Adjust if creativity needed

4. **Token Management**:
   - Gemini: Up to 1024 tokens for detailed responses
   - Ollama: 200-300 tokens for concise responses

---

## Testing & Validation

### Test Scenarios

1. **Straightforward Question**
   - Verify direct answer format
   - Check citation accuracy
   - Validate formatting

2. **Complex Multi-Part Query**
   - Confirm all aspects addressed
   - Verify logical organization
   - Check cross-references between sections

3. **Missing Information Query**
   - Verify professional "not found" message
   - Check for alternative suggestions
   - Validate tone appropriateness

4. **Comparison Request**
   - Confirm structure compliance
   - Verify balanced presentation
   - Check table formatting accuracy

---

## Maintenance & Updates

The enhanced prompts are located in: `BACKEND/app/services/rag.py`

**Key Variables**:
- `SYSTEM_PROMPT`: Primary Gemini instructions
- `OLLAMA_SYSTEM_PROMPT`: Local model instructions
- `COMPARISON_PROMPT`: Detailed comparison template
- `OLLAMA_COMPARISON_PROMPT`: Fast comparison template
- `user_message`: Query framework

**Modification Process**:
1. Update the prompt string in rag.py
2. Test with sample queries
3. Verify syntax (no quote/format issues)
4. Validate output quality
5. Deploy and monitor

---

## Troubleshooting

### Issue: Output not following structure

**Solution**: 
- Increase temperature to 0.3 slightly for more natural interpretation
- Check that system prompt is being used
- Verify context is properly formatted

### Issue: Poor citations or missing sources

**Solution**:
- Ensure build_context_from_chunks includes proper metadata
- Verify [Source: ...] format in prompts
- Check document name mapping

### Issue: Inconsistent formatting

**Solution**:
- Standardize markdown in prompts
- Use clear section delimiters
- Include formatting examples in system prompt

### Issue: Responses too short or too long

**Solution**:
- Adjust max_output_tokens parameter
- Use Ollama for concise responses
- Use Gemini for detailed analysis
- Specify target length in prompt if needed

---

## Summary

The enhanced prompt system provides:

✅ **Professional Output**: Formal language, proper terminology, clean formatting  
✅ **Accurate Results**: Clear instructions, proper citations, evidence-based  
✅ **Consistent Quality**: Structured approaches, visual clarity, professional standards  
✅ **User Flexibility**: Different modes for different needs  
✅ **Comprehensive Guidance**: Detailed instructions for LLM behavior  

All implementations prioritize accuracy, professionalism, and user experience while maintaining legal standards and best practices.
