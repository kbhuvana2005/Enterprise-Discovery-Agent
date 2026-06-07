import streamlit as st
import pdfplumber
import pandas as pd
from groq import Groq
from PIL import Image
import pytesseract
import json
from PIL import Image
import pytesseract
import os
from dotenv import load_dotenv
from groq import Groq

pytesseract.pytesseract.tesseract_cmd = (
    r"D:\discovery-agent\tesseract\tesseract.exe"
)

load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)


# PAGE CONFIG
st.set_page_config(
    page_title="Enterprise Discovery Agent",
    page_icon="🤖",
    layout="wide"
)

with st.sidebar:

    st.markdown("## Workflow")

    selected_level = st.radio(
        "",
        [
            "🔍 Level 1 - Discovery",
            "🔗 Level 2 - Gap Analysis",
            "⚙️ Level 3 - Code Generation"
        ]
    )

st.title("🤖 Enterprise Discovery Agent")
st.write(
    "AI-powered system discovery, integration gap analysis, and connector generation platform"
)


# FILE UPLOADER

uploaded_files = st.file_uploader(
    "Upload a document",
    type=["pdf", "txt", "xlsx", "png", "jpg", "jpeg"],
    accept_multiple_files=True
    
)


# TEXT EXTRACTION

def extract_text(file):

    if file.name.endswith(".pdf"):

        text = ""

        with pdfplumber.open(file) as pdf:

            for page in pdf.pages:

                page_text = page.extract_text()

                if page_text:
                    text += page_text + "\n"

        return text

    elif file.name.endswith(".txt"):

        return file.read().decode("utf-8")

    elif file.name.endswith(".xlsx"):

        df = pd.read_excel(file)

        return df.to_string()

    elif file.name.lower().endswith(
        (".png", ".jpg", ".jpeg")
    ):

        image = Image.open(file)

        text = pytesseract.image_to_string(image)

        return text

    return ""


# MAIN

if uploaded_files:

    logs = []

    try:

        with st.spinner("Extracting content..."):

            combined_text=""
            for uploaded_file in uploaded_files:
                file_text=extract_text(
                    uploaded_file
                )
                combined_text+=(
                    f"\n\n===== FILE: {uploaded_file.name} =====\n\n"
                    + file_text
                 )
            extracted_text=combined_text
            #st.code(extracted_text)

        logs.append({
            "step": "Text Extraction",
            "status": "Success"
        })

        st.write(
            "Files uploaded:",
            len(uploaded_files)
        )

        
        with st.container():

            st.subheader("📁 Uploaded Files")

            for file in uploaded_files:

                st.success(
                    f"{file.name}"
                )

        for file in uploaded_files:
             st.write(f"✅ {file.name}")


        if st.button("🚀 Analyze Document"):

            prompt = f"""
You are a Production Grade Discovery Agent.

TASK:
Identify ONLY enterprise systems explicitly
mentioned in the document.

RULES:

1. Never invent systems.
2. Only extract systems present in document.
3. Explicit mention -> confidence 95
4. Partial inference -> confidence 80
5. Uncertain -> confidence 60
6. confidence < 70 => review required
7. Use uploaded filename as source_document.
8. Do not return duplicate systems.
9. If a system appears in multiple documents, return it only once.
10. Identify integrations only if explicitly mentioned.
11. Do not infer integrations.
12. For each integration return:
    - source_system
    - destination_system
    - evidence
13. Evidence must be copied from the document.
14. source_system and destination_system must be named software systems.
15. Do not treat CRM, ERP, HRM, ITSM, Database, Analytics, Email, or Portal as systems.
16. Ignore integrations where either side is not a named application.

Return ONLY valid JSON.

FORMAT:

{{
  "systems": [
    {{
      "name": "",
      "category": "",
      "business_process": "",
      "criticality": "",
      "confidence": 95,
      "source_document": ""
    }}
  ],

  "existing_integrations": [
    {{
      "source_system": "",
      "destination_system": "",
      "evidence": ""
    }}
  ]
}}

SOURCE DOCUMENTS:
{", ".join([f.name for f in uploaded_files])}

DOCUMENT:
{extracted_text}
"""

            with st.spinner("Analyzing..."):

                response = (
                    client.chat.completions.create(
                        model="llama-3.3-70b-versatile",
                        messages=[
                            {
                                "role": "user",
                                "content": prompt
                            }
                        ],
                        temperature=0
                    )
                )

                result = (
                    response
                    .choices[0]
                    .message
                    .content
                )

            logs.append({
                "step": "System Discovery",
                "status": "Success"
            })

            try:

                result = result.replace(
                    "```json",
                    ""
                )

                result = result.replace(
                    "```",
                    ""
                )

                result = result.strip()

                parsed = json.loads(result)
                unique_systems = {}

                
                # VALIDATION LAYER

                document_lower = (
                    extracted_text.lower()
                )

                validated_systems = []
                unique_systems = {}

                for system in parsed.get(
                    "systems",
                    []
                ):

                    system_name = (
                        system.get(
                            "name",
                            ""
                        )
                        .lower()
                        .strip()
                    )

                    if (
                        system_name
                        and system_name
                        in document_lower
                    ):

                        if (
                            "source_document"
                            not in system
                        ):
                            system[
                                "source_document"
                            ] = (
                                "Multiple_files"
                            )

                        confidence = (
                            system.get(
                                "confidence",
                                0
                            )
                        )

                        system[
                            "review_required"
                        ] = (
                            confidence < 70
                        )

                        system_key=system["name"].lower()
                        if system_key not in unique_systems:
                            unique_systems[system_key]=system

                parsed["systems"] = list(unique_systems.values())

                st.session_state["parsed"] = parsed

                logs.append({
                    "step": "Validation",
                    "status": "Success"
                })

                st.success(
                    "✅ Analysis Completed"
                )

                # DASHBOARD

                total_systems = len(
                    parsed["systems"]
                )

                if total_systems > 0:

                    avg_confidence = round(
                        sum(
                            s["confidence"]
                            for s
                            in parsed[
                                "systems"
                            ]
                        )
                        / total_systems
                    )

                else:

                    avg_confidence = 0

                col1, col2, col3 = (
                    st.columns(3)
                )

                with col1:

                    st.metric(
                        "Systems Found",
                        total_systems
                    )

                with col2:

                    st.metric(
                        "Average Confidence",
                        f"{avg_confidence}%"
                    )

                with col3:

                    st.metric(
                        "Validation",
                        "Passed"
                    )
                # INVENTORY

                st.subheader("📊 Enterprise System Inventory")

                inventory_data = []

                for system in parsed["systems"]:

                    inventory_data.append(
                    {
                        "System": system.get("name", ""),
                        "Category": system.get("category", ""),
                        "Business Process": system.get("business_process", ""),
                        "Criticality": system.get("criticality", ""),
                        "Source": ", ".join([f.name for f in uploaded_files])
                    }
                )

                inventory_df = pd.DataFrame(
                    inventory_data
                )

                st.dataframe(
                    inventory_df,
                    use_container_width=True,
                    hide_index=True
                )

                st.divider()
            
                # JSON OUTPUT

                st.subheader(
                    "📄 JSON Output"
                )

                st.json(parsed)

                st.download_button(
                    "⬇ Download JSON Report",
                    data=json.dumps(
                        parsed,
                        indent=4
                    ),
                    file_name="system_inventory.json",
                    mime="application/json"
                )


            except Exception as e:

                st.error(
                    "JSON Validation Failed"
                )

                st.code(result)

                logs.append({
                    "step":
                    "JSON Validation",
                    "status":
                    "Failed",
                    "reason":
                    str(e)
                })

    except Exception as e:

        st.error(str(e))

        logs.append({
            "step": "Processing",
            "status": "Failed",
            "reason": str(e)
        })


if selected_level == "🔗 Level 2 - Gap Analysis":


# LEVEL 2

    if "parsed" in st.session_state:

        parsed = st.session_state["parsed"]

        st.divider()

        st.markdown(
        "## 🔗 Level 2 - Use Case Mapping & Gap Analysis"
    )

        automation_goals = st.text_area(
            "Enter automation goals (one per line)",
            height=200
        )

        st.subheader("📦 Discovered Systems")

        system_names = [
            s["name"]
            for s in parsed["systems"]
        ]

        st.info(
            ", ".join(system_names)
        )

        if st.button("🚀 Analyze Integration Gaps"):

            if not automation_goals.strip():

                st.warning(
                    "Please enter at least one automation goal."
                )

            else:

                with st.spinner(
                    "Analyzing integration gaps..."
                ):

                    system_names = [
                        system["name"]
                        for system in parsed["systems"]
                    ]

                    level2_prompt = f"""
        You are an Enterprise Integration Architect.

        SYSTEMS:

        {chr(10).join(system_names)}

        AUTOMATION GOALS:

        {automation_goals}

        EXISTING INTEGRATIONS:

        {json.dumps(parsed.get("existing_integrations", []), indent=2)}
        

        TASKS:

        1. Map each automation goal to the systems involved.

        2. Identify:
        - source_system
        - destination_system
        - entity_type
        - trigger_event

        3. Mark integration as:
        - Available
        - Missing

        4. Estimate effort:
        - Low
        - Medium
        - High

        5. Assign priority:
    - High
    - Medium
    - Low

    6. Generate dependency mapping.

    For each missing integration, identify:

    - required_integration
    - required_before

    Example:

    {{
    "required_integration": "Workday-ServiceNow",
    "required_before": "Employee Onboarding"
    }}

    7. Generate a summary section containing:

    - total_use_cases
    - missing_integrations
    - high_priority_gaps

    Return ONLY valid JSON.

        IMPORTANT RULES:

    1. Only analyze automation goals provided by the user.
    2. Do not create additional use cases.
    3. Return exactly one output for each automation goal.
    4. Never invent goals not present in the input.
    5. Only use systems provided in SYSTEMS.
    6. If an integration appears in EXISTING INTEGRATIONS,
    mark integration_status = "Available".
    7. Otherwise mark integration_status = "Missing".
    Use ONLY integrations present in EXISTING_INTEGRATIONS.

    If required integration exists:
    integration_status = Available

    Otherwise:
    integration_status = Missing

        Return ONLY valid JSON.

        FORMAT:

    {{
    "use_cases": [
        {{
        "name": "",
        "systems": [],
        "source_system": "",
        "destination_system": "",
        "entity_type": "",
        "trigger_event": "",
        "integration_status": "",
        "effort": "",
        "priority": ""
        }}
    ],

    "dependencies": [
        {{
        "required_integration": "",
        "required_before": ""
        }}
    ],

    "summary": {{
        "total_use_cases": 0,
        "missing_integrations": 0,
        "high_priority_gaps": 0
    }}
    }}
        """
                    

                    response = client.chat.completions.create(
                        model="llama-3.3-70b-versatile",
                        messages=[
                            {
                                "role": "user",
                                "content": level2_prompt
                            }
                        ],
                        temperature=0
                    )

                    level2_result = (
                        response
                        .choices[0]
                        .message
                        .content
                    )

                try:

                    level2_result = (
                        level2_result
                        .replace("```json", "")
                        .replace("```", "")
                        .strip()
                    )

                    level2_parsed = json.loads(
                        level2_result
                    )
                    st.session_state["level2_parsed"] = level2_parsed

                    st.success(
                        "✅ Level 2 Analysis Complete"
                    )

                    # SUMMARY

                    summary = level2_parsed["summary"]

                    col1, col2, col3 = st.columns(3)

                    with col1:
                        st.metric(
                            "Use Cases",
                            summary["total_use_cases"]
                        )

                    with col2:
                        st.metric(
                            "Missing Integrations",
                            summary["missing_integrations"]
                        )

                    with col3:
                        st.metric(
                            "High Priority Gaps",
                            summary["high_priority_gaps"]
                        )

                    st.divider()

                    # USE CASE MAPPING

                    st.subheader(
                        "📋 Use Case Mapping"
                    )

                    usecase_data = []

                    for uc in level2_parsed["use_cases"]:

                        usecase_data.append(
                            {
                                "Use Case": uc["name"],
                                "Source": uc["source_system"],
                                "Destination": uc["destination_system"],
                                "Entity": uc["entity_type"],
                                "Priority": uc["priority"],
                                "Status": uc["integration_status"]
                            }
                        )

                    usecase_df = pd.DataFrame(
                        usecase_data
                    )

                    st.dataframe(
                        usecase_df,
                        use_container_width=True,
                        hide_index=True
                    )

                    st.divider()

                    # DEPENDENCIES

                    st.subheader(
                        "🔗 Missing Integration Dependencies"
                    )

                    dependency_data = []

                    for dep in level2_parsed["dependencies"]:

                        dependency_data.append(
                            {
                                "Required Integration":
                                dep["required_integration"],

                                "Required Before":
                                dep["required_before"]
                            }
                        )

                    dependency_df = pd.DataFrame(
                        dependency_data
                    )

                    st.dataframe(
                        dependency_df,
                        use_container_width=True,
                        hide_index=True
                    )

                except Exception as e:

                    st.error(
                        "Level 2 JSON Parsing Failed"
                    )

                    st.code(level2_result)

if selected_level == "⚙️ Level 3 - Code Generation":

    # LEVEL 3
    

    if "level2_parsed" in st.session_state:

        st.divider()

        st.markdown(
        "## ⚙️ Level 3 - Integration Package Generation"
    )

        dependencies = (
            st.session_state["level2_parsed"]
            .get("dependencies", [])
        )

        if not dependencies:

            st.info(
                "No missing integrations found."
            )

        else:

            if st.button(
                "⚙️ Generate All Integration Packages"
            ):

                generated_packages = []

                with st.spinner(
                    "Generating integration packages..."
                ):

                    for dependency in dependencies:

                        integration_name = (
                            dependency[
                                "required_integration"
                            ]
                        )


                        level3_prompt = f"""
    You are a Senior Enterprise Integration Architect.

    Generate a production-ready integration package.


    INTEGRATION:

    {integration_name}

    CONNECTOR REQUIREMENTS:

    - Authentication
    - Create operation
    - Read operation
    - Update operation
    - Delete operation
    - Cursor or page-based pagination
    - HTTP 429 rate limit handling
    - Retry logic with exponential backoff
    - Structured logging
    - Exception handling

    Agent YAML Requirements:

    Must contain:

    - system_prompt
    - tools
    - workflow_steps
    - test_scenarios

    Unit Test Requirements:

    Must contain tests for:

    - authentication
    - CRUD
    - pagination
    - rate limiting
    - retry logic
    - error handling

    README Requirements:

    - setup instructions
    - configuration
    - execution steps

    Return your response EXACTLY in this format:

    ===CONNECTOR===
    <connector code>

    ===AGENT_YAML===
    <yaml>

    ===UNIT_TESTS===
    <tests>

    ===README===
    <readme>

    ===REQUIREMENTS===
    <requirements>

    Do not return JSON.
    Do not use markdown.
    Do not use triple backticks.
    """

                        try:

                            response = (
                                client.chat.completions.create(
                                    model="llama-3.3-70b-versatile",
                                    messages=[
                                        {
                                            "role": "user",
                                            "content": level3_prompt
                                        }
                                    ],
                                    temperature=0
                                )
                            )

                            level3_result = (
                                response
                                .choices[0]
                                .message
                                .content
                            )

                            sections = {}

                            markers = [
                                "CONNECTOR",
                                "AGENT_YAML",
                                "UNIT_TESTS",
                                "README",
                                "REQUIREMENTS"
                            ]

                            for i, marker in enumerate(markers):

                                start = level3_result.find(
                                    f"==={marker}==="
                                )

                                if start == -1:
                                    continue

                                start += len(
                                    f"==={marker}==="
                                )

                                if i < len(markers) - 1:

                                    next_marker = markers[i + 1]

                                    end = level3_result.find(
                                        f"==={next_marker}===",
                                        start
                                    )

                                    content = level3_result[
                                        start:end
                                    ].strip()

                                else:

                                    content = level3_result[
                                        start:
                                    ].strip()

                                sections[marker] = content

                            level3_result = (
                                level3_result
                                .replace("```json", "")
                                .replace("```", "")
                                .strip()
                            )


                            folder_name = (
                                integration_name
                                .lower()
                                .replace("-", "_")
                                .replace(" ", "_")
                            )

                            folder_path = os.path.join(
                                "generated",
                                folder_name
                            )

                            os.makedirs(
                                folder_path,
                                exist_ok=True
                            )

                            # connector.py
                            with open(
                                os.path.join(
                                    folder_path,
                                    "connector.py"
                                ),
                                "w",
                                encoding="utf-8"
                            ) as f:

                                f.write(
                                    sections["CONNECTOR"]
                                )

                            # agent.yaml
                            with open(
                                os.path.join(
                                    folder_path,
                                    "agent.yaml"
                                ),
                                "w",
                                encoding="utf-8"
                            ) as f:

                                f.write(
                                    sections["AGENT_YAML"]
                                )

                            # tests
                            with open(
                                os.path.join(
                                    folder_path,
                                    "test_connector.py"
                                ),
                                "w",
                                encoding="utf-8"
                            ) as f:

                                f.write(
                                    sections["UNIT_TESTS"]
                                )

                            # README
                            with open(
                                os.path.join(
                                    folder_path,
                                    "README.md"
                                ),
                                "w",
                                encoding="utf-8"
                            ) as f:

                                f.write(
                                    sections["README"]
                                )

                            # requirements
                            with open(
                                os.path.join(
                                    folder_path,
                                    "requirements.txt"
                                ),
                                "w",
                                encoding="utf-8"
                            ) as f:

                                f.write(
                                    sections["REQUIREMENTS"]
                                )

                            generated_packages.append(
                                {
                                    "integration":
                                    integration_name,

                                    "folder":
                                    folder_path
                                }
                            )

                        except Exception as e:

                            st.error(
                                f"{integration_name} failed"
                            )

                            st.exception(e)

                st.success(
                    f"Generated {len(generated_packages)} packages"
                )
                col1, col2, col3 = st.columns(3)

                with col1:
                    st.metric(
                        "Packages Generated",
                        len(generated_packages)
                    )

                with col2:
                    st.metric(
                        "Connectors",
                        len(generated_packages)
                    )

                with col3:
                    st.metric(
                        "Artifacts Created",
                        len(generated_packages) * 5
                    )

                st.divider()

                st.markdown(
                    "## ⚙️ Generated Integration Packages"
                )

                for package in generated_packages:

                    folder_path = package["folder"]

                    st.markdown(
                        f"### 📦 {package['integration']}"
                    )

                

                    files = [
                        "connector.py",
                        "agent.yaml",
                        "test_connector.py",
                        "README.md",
                        "requirements.txt"
                    ]

                    for file_name in files:

                        file_path = os.path.join(
                            folder_path,
                            file_name
                        )

                        if os.path.exists(file_path):

                            with open(
                                file_path,
                                "r",
                                encoding="utf-8"
                            ) as f:

                                content = f.read()

                            with st.expander(f"{file_name}"):

                                if file_name.endswith(".py"):

                                    st.code(
                                        content,
                                        language="python"
                                    )

                                elif file_name.endswith(".yaml"):

                                    st.code(
                                        content,
                                        language="yaml"
                                    )

                                else:

                                    st.code(content)

                
            st.divider()

            st.caption(
                "Built for Aivar AI/ML Hiring Challenge | Enterprise Discovery Agent"
            )