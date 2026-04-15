import requests
import os
import sqlite3
import time
from dotenv import load_dotenv


load_dotenv()
API_KEY = os.getenv("OPENAI_API_KEY")
HEADERS = {"Authorization": f"Bearer {API_KEY}"}
BASE_URL = "https://api.openai.com/v1"

def init_db():
    """Requirement: SQLite Setup for permanent chat storage"""
    conn = sqlite3.connect('ai_lab_history.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS chat_logs 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT, content TEXT, model TEXT)''')
    conn.commit()
    conn.close()

def save_to_db(role, content, model):
    """Saves conversation turns to the database"""
    conn = sqlite3.connect('ai_lab_history.db')
    c = conn.cursor()
    c.execute("INSERT INTO chat_logs (role, content, model) VALUES (?, ?, ?)", (role, content, model))
    conn.commit()
    conn.close()

def get_old_history():
    """Retrieves all past messages (Bonus 2c)"""
    conn = sqlite3.connect('ai_lab_history.db')
    c = conn.cursor()
    c.execute("SELECT id, role, content, model FROM chat_logs")
    rows = c.fetchall()
    conn.close()
    return rows


def run_ultimate_ai():
    init_db()
    conv_id = None
    
 
    try:
        res = requests.post(f"{BASE_URL}/conversations", headers=HEADERS)
        conv_id = res.json().get("id")
    except Exception:
        pass

    last_response_id = None
    chat_history = [] 
    
    # Bonus 1: Model Selection Setup
    available_models = ["gpt-4o-mini", "gpt-4-turbo", "claude-3-haiku", "llama-3-8b"]
    current_model = available_models[0] 

    print("\n" + "="*60)
    print("AI LAB ASSISTANT PRO - FINAL EDITION")
    print("="*60)
    print(f"ACTIVE MODEL: {current_model} | SESSION: {conv_id}")
    print("-" * 60)

    next_input = None

    while True:
     
        if next_input:
            user_input = next_input
            next_input = None
        else:
            user_input = input("\nYou: ").strip() 

        if not user_input: continue
        if user_input.lower() == 'exit': break

      
        
       
        if user_input.lower() == 'model':
            print("\n--- Available Models ---")
            for idx, m in enumerate(available_models, 1):
                print(f"{idx}. {m}")
            
            choice = input("\nSelect model number: ").strip()
            try:
                index = int(choice) - 1
                if 0 <= index < len(available_models):
                    current_model = available_models[index]
                    print(f" Model switched to: {current_model}")
                else:
                    print(" Invalid choice. Staying on current model.")
            except ValueError:
                print(" Please enter a number.")
            continue 

       
        if user_input.lower() == 'db':
            print("\n--- PERMANENT DATABASE RECORDS ---")
            for row in get_old_history(): 
                print(f"#{row[0]} [{row[3]}] {row[1].upper()}: {row[2]}")
            continue

        # View Session History
        if user_input.lower() == 'history':
            print("\n--- CURRENT SESSION HISTORY ---")
            for i, msg in enumerate(chat_history): 
                print(f"[{i}] {msg['role'].upper()}: {msg['content']}")
            continue

        # Bonus 2d: Delete Last Turn
        if user_input.lower() == 'delete':
            if len(chat_history) >= 2:
                chat_history = chat_history[:-2]
                last_response_id = None 
                print(" Last exchange removed.")
            continue

        # Bonus 2d: Edit Last Prompt
        if user_input.lower() == 'edit':
            if len(chat_history) >= 2:
                next_input = input(f"New prompt (was: '{chat_history[-2]['content']}'): ")
                chat_history = chat_history[:-2]
                last_response_id = None
                print(" Resending...")
                continue

        # Bonus 2d: Re-generate Response
        if user_input.lower() == 'regen':
            if len(chat_history) >= 2:
                next_input = chat_history[-2]['content']
                chat_history = chat_history[:-1] 
                print(" Re-generating...")
                continue

      
        payload = {
            "model": current_model,
            "temperature": 0.7
        }
        
        if last_response_id:
            payload["previous_response_id"] = last_response_id
        else:
            payload["conversation"] = conv_id

       
        if user_input.lower() == 'news':
            payload["tools"] = [{"type": "web_search_preview"}]
            payload["input"] = "What are the latest world news updates today?"
        
     
        elif user_input.lower() == 'image':
            payload["input"] = [
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": "What objects and colors are in this image?"},
                        {"type": "input_image", "image_url": "https://m.media-amazon.com/images/I/81fnh45eUzL._AC_SX679_.jpg"}
                    ]
                }
            ]
        
    
        elif user_input.lower() == 'story':
            payload["temperature"] = 1.0
            payload["input"] = [
                { "role": "system", "content": [{"type": "input_text", "text": "You are a witty comedian."}] },
                { "role": "user", "content": [{"type": "input_text", "text": "Tell me a 3-line story about space."}] }
            ]
        
        else:
            payload["input"] = user_input

     
        try:
            print("AI is typing...", end="\r")
            response = requests.post(f"{BASE_URL}/responses", headers=HEADERS, json=payload)
            
            if response.status_code == 200:
                data = response.json()
                ai_reply = ""
                outputs = data.get('output', [])
                for out in outputs:
                    for item in out.get('content', []):
                        if 'text' in item: ai_reply += item['text']

                # Bonus 2a: Word-by-word streaming effect
                print("\rAI: ", end="")
                for word in ai_reply.split():
                    print(word, end=" ", flush=True)
                    time.sleep(0.04)
                print()

                last_response_id = data.get("id")
                
              
                if user_input.lower() not in ['news', 'image', 'story']:
                    chat_history.append({"role": "user", "content": user_input})
                    save_to_db("user", user_input, current_model)
                
                chat_history.append({"role": "assistant", "content": ai_reply})
                save_to_db("assistant", ai_reply, current_model)
            else:
                print(f"\n API Error {response.status_code}: {response.text}")
        except Exception as e:
            print(f"\n Network Exception: {e}")

if __name__ == "__main__":
    run_ultimate_ai()