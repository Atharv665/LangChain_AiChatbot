import streamlit as st
from main import chat  # Import your chat function from main.py
from main import RAGtodiscord
from main import RAGtoemail
from main import RAGtofacebook
from main import RAGtoreddit
from main import RAGtotelegram


st.title("Messenger App")

# Create two tabs
tab1, tab2 = st.tabs(["Actions Without RAG", "Actions with RAG"])

# ------------------- Tab 1: Chat -------------------
with tab1:
    st.subheader("Send a message or ask a question")

    # File upload (optional)
    uploaded_file = st.file_uploader("Choose a file (optional)", type=["pdf", "docx", "txt", "csv"])

    # User query input (required)
    user_query = st.text_input("Ask a question about the document or send a message to Discord:")

    # Action button to run the chatbot
    if st.button("Process", key="process_tab1"):
        file_path = None
        if uploaded_file:
            # Save the uploaded file to a temporary path
            with open(f"{uploaded_file.name}", "wb") as f:
                f.write(uploaded_file.getbuffer())
            file_path = f"{uploaded_file.name}"

        # Call the chat function
        response = chat(user_query, file_path)

        # Display the response
        st.write(f"Response: {response}")

# ------------------- Tab 2: Empty -------------------
with tab2:
    st.subheader("Retrieve info from file and send via platform")

    # Platform selection
    platform = st.selectbox("Select a platform for RAG action:", ["Discord", "Reddit", "Email","Facebook"])

    # File upload (required for RAG)
    rag_file = st.file_uploader("Choose a file for RAG:", type=["pdf", "docx", "txt", "csv"], key="rag_file")

    rag_query = st.text_input(
    "Enter the query to retrieve from the document:",
    key="rag_query"
    )


    # Dynamic fields based on platform
    if platform == "Discord":
        discord_webhook = st.text_input("Enter the Discord webhook URL:", key="discord_webhook")
    elif platform == "Reddit":
        reddit_username = st.text_input("Enter the Username of the reddit user:", key="reddit_username")
        reddit_subject = st.text_input("Enter the Subject of your message:", key="reddit_subject")
    elif platform == "Email":
        email_address = st.text_input("Enter the recipient's email address:", key="email_address")
        email_subject = st.text_input("Enter the email subject:", key="email_subject")
    elif platform == "Facebook":
        facebook_fullname = st.text_input("Enter the full name of the recipent", key="facebook_fullname")

    # Action button
    if st.button("Send RAG", key="send_rag"):
        if not rag_file or not rag_query:
            st.warning("Please provide the file and the query.")
        else:
            file_path = f"{rag_file.name}"
            with open(file_path, "wb") as f:
                f.write(rag_file.getbuffer())

            # Call appropriate function based on platform
            if platform == "Discord":
                if not discord_webhook:
                    st.warning("Please enter the Discord webhook URL.")
                else:
                    response = RAGtodiscord(file_path, rag_query, discord_webhook)
                    st.write(f"Response: {response}")

            elif platform == "Reddit":
                if not reddit_username or not reddit_subject:
                    st.warning("Please enter the Reddit username and subject.")
                else:
                    reddit_params = f"{reddit_username},{reddit_subject}"
                    response = RAGtoreddit(file_path, rag_query, reddit_params)
                    st.write(f"Response: {response}")

            elif platform == "Email":
                if not email_address or not email_subject:
                    st.warning("Please enter the email address and subject.")
                else:
                    email_params = f"{email_address},{email_subject}"
                    response = RAGtoemail(file_path, rag_query, email_params)
                    st.write(f"Response: {response}")
            elif platform == "Facebook":
                if not facebook_fullname:
                    st.warning("Please enter the email address and subject.")
                else:
                    response = RAGtofacebook(file_path, rag_query, facebook_fullname)
                    st.write(f"Response: {response}")
