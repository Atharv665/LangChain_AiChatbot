from langchain_openai import ChatOpenAI
from langchain_community.document_loaders import TextLoader
from langchain.indexes import VectorstoreIndexCreator
from langchain_openai import OpenAIEmbeddings
from langchain_community.document_loaders.csv_loader import CSVLoader
import os
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.document_loaders import AzureAIDocumentIntelligenceLoader
import requests
from langchain_core.messages import HumanMessage
from langgraph.prebuilt import create_react_agent
from langchain_core.tools import Tool
from email.message import EmailMessage
import ssl
import smtplib
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
import praw
import os
from dotenv import load_dotenv
from flask import Flask
import fitz


load_dotenv()
app = Flask(__name__)

config = {
    "recursion_limit": 70  # Increase the limit as needed
}

def fillform():
    pdf_document = "sample_pdf.pdf"
    doc = fitz.open(pdf_document)
# Iterate through each page and fill fields based on their type
    for page in doc:
        for field in page.widgets():
            field_type = field.field_type
            field_name = field.field_name

            # Handle text fields
            if field_type == 7:  # Text input fields
                if field_name == "Name":
                    field.field_value = "John Doe"
                elif field_name == "Address":
                    field.field_value = "123 Main St, Springfield"
                elif field_name == "Text5":
                    field.field_value = "Sample text for Text5"
                elif field_name == "Text6":
                    field.field_value = "Sample text for Text6"
                field.update()  # Ensure field is updated

            # Handle dropdown fields
            elif field_type == 3:  # Dropdown fields
                if field_name == "Dropdown1":
                    field.field_value = "25"
                elif field_name == "Dropdown2":
                    field.field_value = "Jan"
                elif field_name == "Dropdown3":
                    field.field_value = "2025"
                field.update()

            # Handle checkboxes
            elif field_type == 2:  # Checkbox fields
                if field_name == "Check Box1" or field_name == "Check Box2":
                    field.field_value = "Yes"  # Check these boxes
                field.update()

            # Handle radio button groups
            elif field_type == 5:  # Radio button group
                if field_name == "Group6":
                    field.field_value = "Yes"  # Select a radio button in Group6
                field.update()

            # Handle buttons
            elif field_type == 1:  # Button fields
                print(f"Button field detected: {field_name}")

    # Save the filled form
    doc.save("trash_form.pdf")
    doc.close()
  
def getfacebookrecipientid(full_name):
    page_access_token = os.getenv('fb_page_access_token')
    page_id = os.getenv('fb_pageid')

    url = f'https://graph.facebook.com/{page_id}/conversations?fields=participants&access_token={page_access_token}'
    response = requests.get(url)
    print(response.json())
    if response.status_code == 200:
        data = response.json()
        
        if 'data' in data:
            for conversation in data['data']:
                participants = conversation.get('participants', {}).get('data', [])
                
                for participant in participants:
                    if participant.get('name') == full_name:
                        psid = participant.get('id')
                        print(f"PSID for {full_name}: {psid}")
                        return psid
        print(f"No PSID found for {full_name}.")
    else:
        print(f"Failed to fetch data. Status code: {response.status_code}")
    
    return None


def sendfacebookmsg(fullname,message):
    """
    Send a facebook message to a specifified username.

    Args:
        fullname (str): The fullname of the user.
        message (str): The message to send to the user.

      
        
    Returns:
        str: The answer to the query based on the document context.
    """
    page_access_token= os.getenv('fb_page_access_token')

    recipent_id=getfacebookrecipientid(fullname)

    url = f"https://graph.facebook.com/v16.0/me/messages?access_token={page_access_token}"
    payload = {
        "recipient": {
            "id": recipent_id  # The PSID of the recipient
        },
        "message": {
            "text": message
        }
    }
    response = requests.post(url, json=payload)

   



def parameterextractor(message,filename):
    # Initialize the language model
    model = ChatOpenAI(
        model="gpt-4",
        api_key= os.getenv('chatgpt_api_key')
    )

    # Define the prompt to extract the URL
    prompt = ChatPromptTemplate.from_template(
        """
        You are an advanced parameter extractor that extracts parameters from user's requests to pass into functions.
        If the user specifies the following apps-Discord,Email,Facebook,Telegram and Reddit.Try to extract the parameters defined below to be
        used in set functions.If the user is using a app not specified in the message,just output the filename if one is specifed.

        Only extract the parameters for the app that is specified in the user's message.

        Sometimes for the email the user may as you to generate a body content message,in that case generate a body message to send for the user.

        Discord: Extract the message,followed by the webhook url
        Email: Extract the Email to send to,followed by the subject of the email,followed by the main message.
        Reddit: Extract the User's Username,followed by the subject of the message,followed by the message itself
        Facebook: Extract the User's Fullname
        Telegram: Extract the User's message,followed by the first name,followed by the last name

        For discord,output should be in the format:message,webhook url. (example:https://discord.com/api/webhooks/balabla)
        For email,output should be in the format:email,subject,main message. (example:john@gmail.com,Check out my new video!,Video Link:https//Youtube.com)
        For Reddit,output should be in the format:username,subject,message.
        For Facebook,output should be in the format:Full name.
        For Telegram,output should be in the format:message,first name,last name.

        Sometimes the email body content is pre set by another function, in that case just return the email and subject.
        Sometimes the reddit message is pre set by another function,and if the message is not provided just return the reddit username and subject.
        Sometimes the telegram message is pre set by another function, in that case just return the first name and last name.
        Sometimes the discord message is pre set by another function, in that case just return the webhook url.

        Do not output unnecessary text,only output the needed text.

        The user's text is : {text}
        The filename is : {filename}

        """
    )

    # Output parser to process the output
    output_parser = StrOutputParser()

    # Construct the chain (prompt -> model -> output parsing)
    chain = prompt | model | output_parser

    # Invoke the chain with the user's message as input
    response = chain.invoke({"text": message,"filename":filename})

    print(response)

    # Return the extracted URL
    return response.strip()


def sendredditmsg(reddit_params):
    """
    Sends a Reddit message using the extracted parameters from the user's request.


   Args:
        reddit_parameters (str): A string containing the Reddit username, subject of the message,message.

    """
    print("reddit tool called")
    redditusername, subject, message = [x.strip() for x in reddit_params.split(",", 2)]

    username=os.getenv('reddit_username')
    password=os.getenv('reddit_password')
    client_id=os.getenv('reddit_clientid')
    client_secret=os.getenv('reddit_client_secret')
    reddit_instance=praw.Reddit(
        client_id=client_id,
        client_secret=client_secret,
        username=username,
        password=password,
        user_agent="Langchainmessenger"
        
        )
    recipient_username = redditusername  # Replace this with the recipient's Reddit username
    subject = subject
    message = message

    # Send a direct message
    try:
        reddit_instance.redditor(recipient_username).message(subject, message)
        return(f"{message}\nMessage sent to {recipient_username}")
    except Exception as e:
        print(f"An error occurred: {e}")
 

    
def RAGtodiscord(filename, query,url):
    """
    Retrieves and processes a document, then answers a query based on the context of the document,and then sends the answer to a discord channel


    Args:
        filename (str): The name of the file to process (e.g., .pdf, .docx).
        query (str): The question to ask based on the document content.
        url (str): The webhook URL of the Discord channel.
        
    Returns:
        str: The answer to the query based on the document context.
    """
    embeddings = OpenAIEmbeddings(api_key=os.getenv('chatgpt_api_key'))
    llm = ChatOpenAI(api_key=os.getenv('chatgpt_api_key'))
    key = os.getenv('azure_key')
    endpoint = os.getenv('azure_endpoint')

    
   
    file_extension = os.path.splitext(filename)[1].lower()  

    if file_extension == ".csv":
        loader = CSVLoader(file_path=filename)
    elif file_extension == ".txt":
        loader = TextLoader(filename)
    elif file_extension == ".pdf":
        loader = PyPDFLoader(filename)
    elif file_extension in [".docx", ".xlsx", ".pptx"]:
        loader = AzureAIDocumentIntelligenceLoader(
        api_endpoint=endpoint, api_key=key, file_path=filename, api_model="prebuilt-layout", api_version="2023-10-31-preview",mode="markdown"
        )
    else:
        raise ValueError(f"Unsupported file format: {file_extension}")

    index = VectorstoreIndexCreator(embedding=embeddings).from_loaders([loader])

    ans = index.query(query, llm=llm)
    print(ans)
    payload={
    "content":ans

    }
    
    res=requests.post(url,payload)
    try:
    # Send the payload as a POST request to the given URL
        res = requests.post(url, json=payload)

    # Check if the status code is 204 (success)
        if res.status_code == 204:
            return (f"{ans}Message sent successfully.")
        else:
            return f"Failed to send message. Status code: {res.status_code}"

    except requests.exceptions.RequestException as e:
            return f"Failed to send message due to an exception: {e}"


def RAG(filename, query):
    """
    Retrieves and processes a document, then answers a query based on the context of the document.

    Args:
        filename (str): The name of the file to process (e.g., .pdf, .docx).
        query (str): The question to ask based on the document content.
        
    Returns:
        str: The answer to the query based on the document context.
    """
    embeddings = OpenAIEmbeddings(api_key=os.getenv('chatgpt_api_key'))
    llm = ChatOpenAI(api_key=os.getenv('chatgpt_api_key'))
    key = os.getenv('azure_key')
    endpoint =  os.getenv('azure_endpoint')

   
    file_extension = os.path.splitext(filename)[1].lower()  

    if file_extension == ".csv":
        loader = CSVLoader(file_path=filename)
    elif file_extension == ".txt":
        loader = TextLoader(filename)
    elif file_extension == ".pdf":
        loader = PyPDFLoader(filename)
    elif file_extension in [".docx", ".xlsx", ".pptx"]:
        loader = AzureAIDocumentIntelligenceLoader(
        api_endpoint=endpoint, api_key=key, file_path=filename, api_model="prebuilt-layout", api_version="2023-10-31-preview",mode="markdown"
        )
    else:
        raise ValueError(f"Unsupported file format: {file_extension}")

    index = VectorstoreIndexCreator(embedding=embeddings).from_loaders([loader])

    ans = index.query(query, llm=llm)
    print(ans)
    return(ans)



def RAGtoreddit(filename, query,reddit_params):
    """
    Retrieves and processes a document, then answers a query based on the context of the document and then sends the information as a reddit message to a reddit username with a subject.

    Args:
        filename (str): The name of the file to process (e.g., .pdf, .docx).
        query (str): The question to ask based on the document content.
        
    Returns:
        str: The answer to the query based on the document context.
    """
    embeddings = OpenAIEmbeddings(api_key=os.getenv('chatgpt_api_key'))
    llm = ChatOpenAI(api_key=os.getenv('chatgpt_api_key'))
    key = os.getenv('azure_key')
    endpoint = os.getenv('azure_endpoint')

   
    file_extension = os.path.splitext(filename)[1].lower()  

    if file_extension == ".csv":
        loader = CSVLoader(file_path=filename)
    elif file_extension == ".txt":
        loader = TextLoader(filename)
    elif file_extension == ".pdf":
        loader = PyPDFLoader(filename)
    elif file_extension in [".docx", ".xlsx", ".pptx"]:
        loader = AzureAIDocumentIntelligenceLoader(
        api_endpoint=endpoint, api_key=key, file_path=filename, api_model="prebuilt-layout", api_version="2023-10-31-preview",mode="markdown"
        )
    else:
        raise ValueError(f"Unsupported file format: {file_extension}")

    index = VectorstoreIndexCreator(embedding=embeddings).from_loaders([loader])

    ans = index.query(query, llm=llm)
    print(ans)
    print("reddit tool called")
    redditusername, subject = [x.strip() for x in reddit_params.split(",", 2)]

    username=os.getenv('reddit_username')
    password=os.getenv('reddit_password')
    client_id=os.getenv('reddit_clientid')
    client_secret=os.getenv('reddit_client_secret')
    reddit_instance=praw.Reddit(
        client_id=client_id,
        client_secret=client_secret,
        username=username,
        password=password,
        user_agent="Langchainmessenger"
        
        )
    recipient_username = redditusername  # Replace this with the recipient's Reddit username
    subject = subject
    message = ans

    # Send a direct message
    try:
        reddit_instance.redditor(recipient_username).message(subject, message)
        return(f"{ans}\nMessage sent to {recipient_username}")
    except Exception as e:
        return(f"An error occurred: {e}")

def RAGtofacebook(filename, query,fullname):
    """
    Retrieves and processes a document, then answers a query based on the context of the document and then sends the answer to the user via a facebook message.

    Args:
        filename (str): The name of the file to process (e.g., .pdf, .docx).
        query (str): The question to ask based on the document content.
        fullname (str): The fullname of the user receiving the facebook message.
        
    Returns:
        str: The answer to the query based on the document context.
    """
    embeddings = OpenAIEmbeddings(api_key=os.getenv('chatgpt_api_key'))
    llm = ChatOpenAI(api_key=os.getenv('chatgpt_api_key'))
    key = os.getenv('azure_key')
    endpoint = endpoint = os.getenv('azure_endpoint')

   
    file_extension = os.path.splitext(filename)[1].lower()  

    if file_extension == ".csv":
        loader = CSVLoader(file_path=filename)
    elif file_extension == ".txt":
        loader = TextLoader(filename)
    elif file_extension == ".pdf":
        loader = PyPDFLoader(filename)
    elif file_extension in [".docx", ".xlsx", ".pptx"]:
        loader = AzureAIDocumentIntelligenceLoader(
        api_endpoint=endpoint, api_key=key, file_path=filename, api_model="prebuilt-layout", api_version="2023-10-31-preview",mode="markdown"
        )
    else:
        raise ValueError(f"Unsupported file format: {file_extension}")

    index = VectorstoreIndexCreator(embedding=embeddings).from_loaders([loader])

    ans = index.query(query, llm=llm)
    print(ans)

    page_access_token="EAAHwhqcvOL4BO04zTCGn1PpR656kx86QHYRil0AelprQigXx4KNtDkV01GlUnZCECxIZCMU984H0pFUgD7TWg6lEMAdmbIezr16Fzp5eDd39jG7HTsSpkyrrwGx5dROw3HCHJejUidkbdX1zb1ZCWZA0vBxmQ0ED5b7bggJbZB59ekwjeCBuQfr9rAvC3xqSxZBRzQcCzX6Y1zZA5d3OxynBqUdUyHwEtZB0"
    recipent_id=getfacebookrecipientid(fullname)
    if not recipent_id:
        return ans, f"Failed to retrieve PSID for {fullname}"
   

    url = f"https://graph.facebook.com/v16.0/me/messages?access_token={page_access_token}"
    payload = {
        "recipient": {
            "id": recipent_id  # The PSID of the recipient
        },
        "message": {
            "text": ans
        }
    }
    response = requests.post(url, json=payload)
    if response.status_code == 200:
        return (f"{ans}\nMessage successfully sent to facebook user {fullname}")
    else:
        return  (f"{ans}\nFailed to send message. Facebook API returned status code {response.status_code}")
    
   

def RAGtoemail(filename, query,extracted_parameters):
    """
    Retrieves and processes a document, then answers a query based on the context of the document and then sends the answer to an email address.


    Args:
        filename (str): The name of the file to process (e.g., .pdf, .docx).
        query (str): The question to ask based on the document content.
        extracted_parameters (str):The extracted parameters
        
    Returns:
        str: The answer to the query based on the document context.
    """
    embeddings = OpenAIEmbeddings(api_key=os.getenv('chatgpt_api_key'))
    llm = ChatOpenAI(api_key=os.getenv('chatgpt_api_key'))
    key = os.getenv('azure_key')
    endpoint = os.getenv('azure_endpoint')

   
    file_extension = os.path.splitext(filename)[1].lower()  

    if file_extension == ".csv":
        loader = CSVLoader(file_path=filename)
    elif file_extension == ".txt":
        loader = TextLoader(filename)
    elif file_extension == ".pdf":
        loader = PyPDFLoader(filename)
    elif file_extension in [".docx", ".xlsx", ".pptx"]:
        loader = AzureAIDocumentIntelligenceLoader(
        api_endpoint=endpoint, api_key=key, file_path=filename, api_model="prebuilt-layout", api_version="2023-10-31-preview",mode="markdown"
        )
    else:
        raise ValueError(f"Unsupported file format: {file_extension}")

    index = VectorstoreIndexCreator(embedding=embeddings).from_loaders([loader])

    ans = index.query(query, llm=llm)
    print(ans)

    email, subject = [x.strip() for x in extracted_parameters.split(",", 2)]

    email_sender = os.getenv('email_sender')
    email_password = os.getenv('email_password')
    email_receiver = email

    em = EmailMessage()
    em['From'] = email_sender
    em['To'] = email_receiver
    em['Subject'] = subject
    em.set_content(ans)

    context = ssl.create_default_context()

    with smtplib.SMTP_SSL('smtp.gmail.com', 465, context=context) as smtp:
        smtp.login(email_sender, email_password)
        smtp.sendmail(email_sender, email_receiver, em.as_string())

    return(f"{ans}\nEmail sent successfully.")


def senddiscordmsg(discord_params):
    print("discmsgsendcalled")
    """
    Send a message to a discord chat using a webhook url.

    Args:
       discord_params (str):A string containing the message and the webhook url.

    Returns:
        None
    """
    message,url = [x.strip() for x in discord_params.split(",", 2)]
    payload={
        "content":message

    }
    try:
        # Send the payload as a POST request to the given URL
        res = requests.post(url, json=payload)

        # Check if the status code is 204 (success)
        if res.status_code == 204:
            return "Message sent successfully."
        else:
            return f"Failed to send message. Status code: {res.status_code}"

    except requests.exceptions.RequestException as e:
        return f"Failed to send message due to an exception: {e}"


def gettelegramchatid(first_name, last_name):
    TOKEN = os.getenv('telegram_token')
    url = f"https://api.telegram.org/bot{TOKEN}/getUpdates"
    response = requests.get(url)
    data = response.json()

    # Check if the response was successful
    if data['ok']:
        # Iterate over the messages in the result
        for update in data['result']:
            # Check if the message contains 'from' and 'chat' information
            if 'message' in update:
                message = update['message']
                chat_info = message['chat']

                # Check if both the first name and last name match the given inputs
                if chat_info.get('first_name') == first_name and chat_info.get('last_name') == last_name:
                    chat_id = chat_info['id']
                    print(f"Chat ID for {first_name} {last_name}: {chat_id}")
                    return chat_id
        else:
            return("Person not found")

def sendtelgrammsg(telegram_params):
    """
    Sends a message to a specified telegram chat using the user's first name and last name.

    Args:
        telegram_params (str): A string containing the message,user's first name and user's last name.   

    Returns:
        None
    """
    message, first_name, last_name = [x.strip() for x in telegram_params.split(",", 2)]
    chat_id = gettelegramchatid(first_name, last_name)

    if chat_id == "Person not found":
        return(f"The chat for {first_name} {last_name} has not been found.Please make sure you have sent a message to the bot first.")
    else:
        TOKEN=os.getenv('telegram_token')
        # CHAT_ID="6269131725"
        url = f"https://api.telegram.org/bot{TOKEN}/sendMessage?chat_id={chat_id}&text={message}"
        r=requests.get(url)
        print(r.json())
        return(f"{message} has been successfully sent to the telegram user {first_name} {last_name}")

def sendmail(extracted_parameters):
    """
    Sends an email using the extracted parameters from the user's request.

    Args:
        extracted_parameters (str): A string containing the email, subject, and body.
    """

    try:
        # Split the extracted parameters into email, subject, and body
        email, subject, body = [x.strip() for x in extracted_parameters.split(",", 2)]

        email_sender = os.getenv('email_sender')
        email_password = os.getenv('email_password')
        email_receiver = email

        em = EmailMessage()
        em['From'] = email_sender
        em['To'] = email_receiver
        em['Subject'] = subject
        em.set_content(body)

        context = ssl.create_default_context()

        with smtplib.SMTP_SSL('smtp.gmail.com', 465, context=context) as smtp:
            smtp.login(email_sender, email_password)
            smtp.sendmail(email_sender, email_receiver, em.as_string())

        print("Email sent successfully.")

    except ValueError:
        print("Failed to parse the email parameters or missing required fields.")




def RAGtotelegram(filename, query,telegram_params):
    print("rag to tele called")
    """
    Retrieves and processes a document, then answers a query based on the context of the document,and then sends the answer to a telegram chat.

    Args:
        filename (str): The name of the file to process (e.g., .pdf, .docx).
        query (str): The question to ask based on the document content.
        telegram_params (str): A string containing the first name and last name of the user.
        
    Returns:
        str: The answer to the query based on the document context.
    """
    embeddings = OpenAIEmbeddings(api_key=os.getenv('chatgpt_api_key'))
    llm = ChatOpenAI(api_key=os.getenv('chatgpt_api_key'))
    key = os.getenv('azure_key')
    endpoint = os.getenv('azure_endpoint')

   
    file_extension = os.path.splitext(filename)[1].lower()  

    if file_extension == ".csv":
        loader = CSVLoader(file_path=filename)
    elif file_extension == ".txt":
        loader = TextLoader(filename)
    elif file_extension == ".pdf":
        loader = PyPDFLoader(filename)
    elif file_extension in [".docx", ".xlsx", ".pptx"]:
        loader = AzureAIDocumentIntelligenceLoader(
        api_endpoint=endpoint, api_key=key, file_path=filename, api_model="prebuilt-layout", api_version="2023-10-31-preview",mode="markdown"
        )
    else:
        raise ValueError(f"Unsupported file format: {file_extension}")

    index = VectorstoreIndexCreator(embedding=embeddings).from_loaders([loader])

    ans = index.query(query, llm=llm)
    print(ans)

    first_name, last_name = [x.strip() for x in telegram_params.split(",", 2)]
    TOKEN=os.getenv('telegram_token')
    CHAT_ID = gettelegramchatid(first_name, last_name)
    if CHAT_ID == "Person not found":
        return(f"{ans}The chat for {first_name} {last_name} has not been found.Please make sure you have sent a message to the bot first.")
    else:
        url = f"https://api.telegram.org/bot{TOKEN}/sendMessage?chat_id={CHAT_ID}&text={ans}"
        r=requests.get(url)
        print(r.json())
        return(f"{ans} Message to telegram has been sent successfully to the user:{first_name} {last_name}")


def chat(message, filename,number=None):
    extracted_url = parameterextractor(message,filename)
    responses = []


    """
    Engages in a conversation with the AI, allowing the AI to invoke various tools.
    The filename and url are optional, allowing flexibility in using the RAG function and sending messages.
    Can handle multiple actions in a single query, such as answering to a question based on the document and sending the result to Discord or Telegram.


    Args:
        message (str): The message or prompt provided by the user.

    Returns:
        None
    """

  

    model = ChatOpenAI(api_key=os.getenv('chatgpt_api_key'))

    tools = [
    Tool(
        name="InformationRetrieval", 
         func=lambda query: responses.append(RAG(filename, query)),  # Example of how to pass arguments dynamically
        description="Useful for when you need to answer questions based on the context of a file provided by the user.",
    ),
    Tool(
        name="MessageDiscord", 
        func=lambda message: responses.append(senddiscordmsg(extracted_url)),  # Example dynamic call
        description="Useful for when you need to send a message to a discord chat using a webhook url.",
    ),
    Tool(
        name="InformationRetrievaltodiscord", 
        func=lambda query: responses.append(RAGtodiscord(filename,query,extracted_url)),  # Example dynamic call
        description="Useful for when you need to retrieve information from a document and send that information to a discord chat",
    ),
    Tool(
        name="MessageTelegram", 
        func=lambda message: responses.append(sendtelgrammsg(extracted_url)),  # Example dynamic call
        description="Useful for when you need to send a telegram message to a telegram chat using the user's first name and last name.",
    ),
     Tool(
        name="InformationRetrievaltotelegram", 
        func=lambda query: responses.append(RAGtotelegram(filename,query,extracted_url)),  # Example dynamic call
        description="Useful for when you need to retrieve information from a document and send that information to a telegram chat using the first name and last name of the user.",
    ),
     Tool(
        name="MessageEmail", 
        func=lambda query: responses.append(sendmail(extracted_url)),  
        description="Useful for when you need to send an email to a specified email address along with the subject and body of the email.",
    ),
     Tool(
        name="InformationRetrievaltoemail", 
        func=lambda query: responses.append(RAGtoemail(filename,query,extracted_url)),  # Example dynamic call
        description="Useful for when you need to retrieve information from a document and send that information to a email address",
    ),
     Tool(
        name="MessageFacebook", 
        func=lambda emailtext: responses.append(sendfacebookmsg(extracted_url,emailtext)),  # Example dynamic call
        description="Useful for when you need to send a facebook message to a username",
    ),
     Tool(
        name="InformationRetrievaltofacebook", 
        func=lambda query: responses.append(RAGtofacebook(filename,query,extracted_url)),  # Example dynamic call
        description="Useful for when you need to retrieve information from a document and send that information via a facebook message to a username.",
    ),
     Tool(
        name="MessageReddit",
        func=lambda query: responses.append(sendredditmsg(extracted_url)),  # Example dynamic call
        description="Useful for when you need to send a Reddit message to a Reddit username along with the subject of the message and the message itself.",
    ),
    Tool(
        name="InformationRetrievaltoreddit",
        func=lambda query: responses.append(RAGtoreddit(filename,query,extracted_url)),  # Example dynamic call
        description="Useful for when you need to retrieve information from a document and send that information via a Reddit message to a Reddit username along with the subject of the message.",
    ),
]

    agent_executor = create_react_agent(model, tools)
    response = agent_executor.invoke({"messages": [HumanMessage(content=message)]},config=config)
        
    # Filter out None values and ensure responses are strings
    filtered_responses = [str(r) for r in responses if r is not None]

    # After all tools have been invoked, aggregate responses
    final_response = "\n".join(filtered_responses)  # Combine responses into a single string

    return final_response  # Return the final response to the frontend


   
# chat('InformationRetrieval("Tell me about Atharv")', filename="atharv.txt")

# chat("answer the question - who is atharv? based on the context in the file provided","atharv.txt")
# senddiscordmsg("FUCK YOU","https://discord.com/api/v9/channels/1287069273692311573/messages")
# sendmail("chaganti.balasubrahmanyam@gmail.com","this is a test","This is a test from python")
# chat("send a Telegram message:hello bro to the user using the first name:A and last name: Atharv")
# chat("can you send a reddit message to the reddit username Ok_Faithlessness4613 with the subject:Cans deez nuts and the message:fungus dinkling?",filename=None)
# sendredditmsg("Ok_Faithlessness4613,from mars!,We welcome u")
# RAGtoreddit("Fake Resume.pdf","Retrieve homersimpson's education","Ok_Faithlessness4613,lmao trash")
# sendfacebookmsg("Kameshwari Kalapatapu","lol")
# sendtelgrammsg("hello,A,Atharv")
# fillform()
# RAG("trash_form.pdf","whats in this file?")
# RAGtodiscord("atharv.txt", "tell me about atharv from the file","https://discord.com/api/webhooks/1287746538059206707/RGoC_jt61hvw_OMMtdN4SkjOoYnc-LtI61B21q3gonjbZc1r7UYj3J5C9eErDXPcf5to")