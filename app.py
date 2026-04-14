from flask import Flask, request, render_template, jsonify, url_for
import sqlite3 as sql
import hashlib as hs
import requests
from cryptography import *
from datetime import datetime as dt
import datetime as time
from config import *
from base64 import b64encode, b64decode
# from facedetect import *  # Disabled: face_recognition module not installed
from pickle import loads, dumps
import os
import re
from combine_models import *
from flask_socketio import SocketIO, emit
from nuditydetector import classify

# Some helper functions (falled back if optional modules are missing)
try:
    # facedetect provides extract_face and compare
    from facedetect import extract_face, compare
except Exception:
    # Provide safe fallbacks so the app can run even if face_recognition/MTCNN
    # are not installed. These fallbacks return values that cause higher-level
    # code to treat the operation as "not available" rather than crash.
    def extract_face(b64):
        # Return 0 to indicate no face detected (matches existing usage)
        return 0

    def compare(stored_face, captured_face):
        # Return a tuple with False (not matching) to keep existing code paths
        return (False,)

# The `upload` function wasn't found elsewhere in the repo. Provide a
# minimal local implementation that saves the provided (possibly encrypted)
# payload into `assets/uploads/` and returns a URL-like path that the app
# can store in the DB. This is intentionally simple — replace with your
# real storage backend (S3, CDN, etc.) if available.
def upload(payload, name, owner_hash):
    try:
        os.makedirs(r"assets/uploads", exist_ok=True)
        # Normalize name and append owner hash to avoid collisions
        safe_name = f"{owner_hash}_{name}"
        out_path = os.path.join(r"assets/uploads", safe_name)
        # payload may be bytes (pickled) or str
        if isinstance(payload, (bytes, bytearray)):
            mode = 'wb'
            data = payload
        else:
            mode = 'w'
            data = str(payload)
        with open(out_path, mode) as f:
            f.write(data)
        # Return a path that the rest of the app can use in IMG src or links
        return out_path
    except Exception as ex:
        print('upload error:', ex)
        return None

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins='*')

DB_PATH = os.path.join("assets", "db", "chatlink.db")

hash = (lambda pswd: hs.sha256(pswd.encode('utf-8')).hexdigest())
genKey = (lambda p1,p2: hs.sha256((p1+p2).encode()).hexdigest()[:16])
check = False

def bytes2url(data):
    dec = b64encode(data[0]).decode('utf-8')
    data_url = f'data:{data[1]};base64,{dec}'
    return data_url


active_users = {}


def get_db_connection():
    conn = sql.connect(DB_PATH)
    conn.row_factory = sql.Row
    return conn


def initialize_database():
    """Bootstrap the local SQLite database if it does not exist yet."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS USER (
            FULLNAME TEXT NOT NULL,
            USERNAME TEXT PRIMARY KEY,
            PASSWORD TEXT NOT NULL,
            AUTH_TYPE INTEGER DEFAULT 1,
            FACE TEXT,
            IMAGE TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS KEYMANAGER (
            USERNAME TEXT PRIMARY KEY,
            PUBLIC TEXT,
            PRIVATE TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS message (
            sender TEXT NOT NULL,
            reciever TEXT NOT NULL,
            message BLOB NOT NULL,
            datetime TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            mtype INTEGER DEFAULT 0,
            delivered INTEGER DEFAULT 0
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS FILEMANAGER (
            USERNAME TEXT NOT NULL,
            FILENAME TEXT NOT NULL,
            URL TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS video_call_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            caller TEXT NOT NULL,
            recipient TEXT NOT NULL,
            event_type TEXT NOT NULL,
            duration INTEGER DEFAULT 0,
            timestamp TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def ensure_message_schema():
    """Ensure the MESSAGE table has a `delivered` column we can use to mark socket delivery."""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        # Try to add the column if it doesn't exist. SQLite will error if it already exists; ignore.
        try:
            cur.execute("ALTER TABLE message ADD COLUMN delivered INTEGER DEFAULT 0")
            conn.commit()
            print('Added `delivered` column to message table')
        except Exception:
            # Column probably exists, ignore
            pass
    except Exception as ex:
        print('ensure_message_schema error:', ex)
    finally:
        try:
            conn.close()
        except:
            pass


# Ensure schema on startup
initialize_database()
ensure_message_schema()

@socketio.on('connect')
def handle_connect():
    print('Client connected')


@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected')
    username = active_users.get(request.sid)
    if username:
        del active_users[request.sid]
        print(f'User {username} disconnected')


@socketio.on('login')
def handle_login(data):
    username = data['username']
    active_users[request.sid] = username
    print(f'User {username} logged in')
    # Debug: print active users mapping
    try:
        print('Active users (sid -> username):', active_users)
    except Exception:
        pass

    # Deliver any undelivered messages to this user (then mark delivered)
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT rowid, sender, message, mtype FROM message WHERE reciever=? AND delivered=0 ORDER BY datetime ASC", (username,))
        rows = cur.fetchall()
        for row in rows:
            rowid, sender, msg_blob, mtype = row
            # Try decrypting with sender->recipient key, fallback to reversed
            payload = None
            try:
                payload = decrypt(msg_blob, genKey(sender, username))
            except Exception:
                try:
                    payload = decrypt(msg_blob, genKey(username, sender))
                except Exception:
                    payload = None
            if payload is not None:
                isFile = True if mtype else False
                sender_meta = cur.execute(
                    "SELECT FULLNAME, IMAGE FROM USER WHERE USERNAME=?",
                    (sender,)
                ).fetchone()
                sender_name = sender_meta[0] if sender_meta else sender
                sender_image = sender_meta[1] if sender_meta else None
                emit('message', [payload, isFile, sender, sender_name, sender_image], room=request.sid)
                try:
                    cur.execute("UPDATE message SET delivered=1 WHERE rowid=?", (rowid,))
                except Exception:
                    pass
        conn.commit()
        conn.close()
    except Exception as ex:
        print('error delivering pending messages on login:', ex)


@socketio.on('message')
def handle_message(data):
    print(data)
    recipient_username = data['recipient']
    file = data['isFile']
    msg = f"<img src='{data['message']}' class='imglim'>" if file else data['message']
    url_pattern = re.compile(r'(https?://\S+)(.*?)(?=\s+https?://\S+|$)')
    matches = url_pattern.findall(data['message'])
    url = True
    res = []
    
    if len(matches) > 0:
        for i in matches:
            res.append(scan_url(i[0]))
        if False in res:
            url = False

    if file == False:
        if url == False:
            msg = "<color style='color: red'>CONTAINS MALICIOUS URL</color>"
        else:
            if not predict(data['message']):
                msg = "<color style='color: red'>CONTAINS HATESPEECH</color>"
    else:
        if classify(data['message']):
            msg = f"<img src='{data['message']}' class='imglim'>"
        else:
            msg = "<color style='color: red'>NUDITY DETECTED</color>"

    
    # msg = f"<img src='{data['message']}' class='imglim'>" if file else data['message']
    encrypted_msg = encrypt(msg, genKey(data['sender'], data['recipient']))
    conn = get_db_connection()
    cursor = conn.cursor()
    # Insert message (delivered defaults to 0)
    cursor.execute("INSERT INTO message (sender, reciever, message) VALUES (?,?,?)", (data['sender'], data['recipient'], encrypted_msg))
    rowid = cursor.lastrowid
    conn.commit()

    # Attempt to send the message via socket if recipient is online; mark delivered if successful
    delivered = False
    for sid, username in active_users.items():
        if username == recipient_username:
            try:
                sender_meta = cursor.execute(
                    "SELECT FULLNAME, IMAGE FROM USER WHERE USERNAME=?",
                    (data['sender'],)
                ).fetchone()
                sender_name = sender_meta[0] if sender_meta else data['sender']
                sender_image = sender_meta[1] if sender_meta else None
                emit('message', [data['message'], file, data['sender'], sender_name, sender_image], room=sid)
                delivered = True
                try:
                    cursor.execute("UPDATE message SET delivered=1 WHERE rowid=?", (rowid,))
                    conn.commit()
                except Exception:
                    pass
            except Exception as ex:
                print('socket emit error:', ex)
    if not delivered:
        print(f'Recipient {recipient_username} not online, message stored (rowid={rowid})')
    conn.close()


# Video Call Event Handlers
@socketio.on('video_call_request')
def handle_video_call_request(data):
    """Handle incoming video call request"""
    caller = data['caller']
    recipient = data['recipient']
    call_id = data['call_id']
    call_type = data.get('call_type', 'video')
    print(f"video_call_request: caller={caller} recipient={recipient} call_id={call_id} call_type={call_type}")

    # Find recipient's socket ID
    found = False
    for sid, username in active_users.items():
        # compare normalized usernames (strip/case) to reduce mismatch issues
        try:
            if str(username).strip().lower() == str(recipient).strip().lower():
                emit('video_call_incoming', {
                    'caller': caller,
                    'call_id': call_id,
                    'timestamp': dt.now().isoformat(),
                    'call_type': call_type
                }, room=sid)
                found = True
                print(f"Emitted video_call_incoming to sid={sid} for user={username}")
                break
        except Exception as ex:
            print('error matching recipient username:', ex)
    if not found:
        print(f"Recipient {recipient} not found in active_users; active: {list(active_users.values())}")


@socketio.on('video_call_answer')
def handle_video_call_answer(data):
    """Handle video call answer (accept/decline)"""
    answer = data['answer']  # 'accept' or 'decline'
    call_id = data['call_id']
    caller = data['caller']
    recipient = data['recipient']
    call_type = data.get('call_type', 'video')
    
    if answer == 'accept':
        # Notify caller that call was accepted
        for sid, username in active_users.items():
            if username == caller:
                emit('video_call_accepted', {
                    'call_id': call_id,
                    'recipient': recipient,
                    'call_type': call_type
                }, room=sid)
                break
    else:
        # Notify caller that call was declined
        for sid, username in active_users.items():
            if username == caller:
                emit('video_call_declined', {
                    'call_id': call_id,
                    'recipient': recipient,
                    'call_type': call_type
                }, room=sid)
                break


@socketio.on('video_call_end')
def handle_video_call_end(data):
    """Handle video call termination"""
    call_id = data['call_id']
    caller = data['caller']
    recipient = data['recipient']
    
    # Notify both parties that call ended
    for sid, username in active_users.items():
        if username in [caller, recipient]:
            emit('video_call_ended', {
                'call_id': call_id,
                'ended_by': caller
            }, room=sid)


@socketio.on('webrtc_offer')
def handle_webrtc_offer(data):
    """Handle WebRTC offer from caller"""
    recipient = data['recipient']
    offer = data['offer']
    call_id = data['call_id']
    print(f"webrtc_offer: call_id={call_id} from={data.get('caller')} to={recipient}")
    # Forward offer to recipient (case-insensitive match)
    for sid, username in active_users.items():
        try:
            if str(username).strip().lower() == str(recipient).strip().lower():
                emit('webrtc_offer', {
                    'offer': offer,
                    'call_id': call_id,
                    'caller': data.get('caller')
                }, room=sid)
                print(f"Forwarded webrtc_offer to sid={sid} user={username}")
                break
        except Exception as ex:
            print('error forwarding webrtc_offer:', ex)


@socketio.on('webrtc_answer')
def handle_webrtc_answer(data):
    """Handle WebRTC answer from recipient"""
    caller = data['caller']
    answer = data['answer']
    call_id = data['call_id']
    print(f"webrtc_answer: call_id={call_id} from={data.get('recipient')} to={caller}")
    # Forward answer to caller (case-insensitive match)
    for sid, username in active_users.items():
        try:
            if str(username).strip().lower() == str(caller).strip().lower():
                emit('webrtc_answer', {
                    'answer': answer,
                    'call_id': call_id,
                    'recipient': data.get('recipient')
                }, room=sid)
                print(f"Forwarded webrtc_answer to sid={sid} user={username}")
                break
        except Exception as ex:
            print('error forwarding webrtc_answer:', ex)


@socketio.on('webrtc_ice_candidate')
def handle_webrtc_ice_candidate(data):
    """Handle ICE candidate exchange"""
    recipient = data['recipient']
    candidate = data['candidate']
    call_id = data['call_id']
    print(f"webrtc_ice_candidate: call_id={call_id} from={data.get('from')} to={recipient}")
    # Forward ICE candidate to recipient (case-insensitive match)
    for sid, username in active_users.items():
        try:
            if str(username).strip().lower() == str(recipient).strip().lower():
                emit('webrtc_ice_candidate', {
                    'candidate': candidate,
                    'call_id': call_id
                }, room=sid)
                # don't break; multiple recipients could match (but normally one)
        except Exception as ex:
            print('error forwarding webrtc_ice_candidate:', ex)


# Video Call Security and Logging
@socketio.on('video_call_log')
def handle_video_call_log(data):
    """Log video call events for security monitoring"""
    caller = data['caller']
    recipient = data['recipient']
    event_type = data['event_type']  # 'start', 'end', 'decline'
    call_duration = data.get('duration', 0)
    
    # Log to database for security audit
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO video_call_logs (caller, recipient, event_type, duration, timestamp) 
        VALUES (?, ?, ?, ?, ?)
    """, (caller, recipient, event_type, call_duration, dt.now().isoformat()))
    conn.commit()
    conn.close()


@socketio.on('video_call_security_check')
def handle_video_call_security_check(data):
    """Perform security checks before allowing video calls"""
    caller = data['caller']
    recipient = data['recipient']
    
    # Check if both users are authenticated and active
    active_normalized = {
        str(username).strip().lower()
        for username in active_users.values()
        if username
    }
    caller_active = str(caller).strip().lower() in active_normalized
    recipient_active = str(recipient).strip().lower() in active_normalized
    
    if not caller_active or not recipient_active:
        emit('video_call_security_failed', {
            'reason': 'User not authenticated or offline',
            'caller': caller,
            'recipient': recipient
        })
        return False
    
    # Additional security checks can be added here
    # For example: rate limiting, blacklist checking, etc.
    
    emit('video_call_security_passed', {
        'caller': caller,
        'recipient': recipient
    })
    return True


@app.route('/webrtc_test')
def webrtc_test():
    """Simple WebRTC test page (helps reproduce and debug audio/video issues).
    Open /webrtc_test in two browser windows, login with two different usernames
    and try a call. The page uses the existing Socket.IO signaling handlers.
    """
    return render_template('webrtc_test.html')
    

@app.route("/home")  
def home():
    return render_template("home.html")

@app.route('/')
def index():
    return render_template('index.html')

@app.route("/log")
def log():
    return render_template("index.html")

logotp_s = {}

@app.route("/login", methods=["POST"])
def login():
    uname = request.form['uname']
    pswd = hash(request.form['pswd'])
    conn = get_db_connection()
    res = conn.execute(
        "SELECT COUNT(*), AUTH_TYPE FROM USER WHERE USERNAME = ? AND PASSWORD = ?",
        (uname, pswd)
    ).fetchone()
    print(res)
    if res[0]:
        if res[1] == 2 or res[1] == 3:
            logotp_s.update({uname: generateOTP(uname)})
        return jsonify({'success': True, 'auth': res[1], 'redirect': url_for('home')})
    else:
        return jsonify({'success': False})


@app.route("/clearchat", methods=["POST"])
def clearchat():
    currentUser = request.form['user']
    currentRecipient = request.form['recipient']

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM message WHERE sender=? AND reciever=? or sender=? AND reciever=?", (currentUser, currentRecipient, currentRecipient, currentUser))
    conn.commit()
    return jsonify({'status': True})


@app.route("/validate2F", methods=["POST"])
def validate2F():
    uname = request.form['uname']
    otp = request.form['otp']
    if otp == str(logotp_s.get(uname)):
        del logotp_s[uname]
        return jsonify({'success': True})
    else:
        return jsonify({'success': False})
    

@app.route("/validate3F", methods=["POST"])
def validate3F():
    res = False
    try:
        uname = request.form['uname']
        img = request.form['img']
        conn = get_db_connection()
        face1 = conn.execute("SELECT FACE FROM USER WHERE USERNAME=?", (uname,)).fetchone()[0]
        face1 = loads(b64decode(face1))
        face2 = extract_face(img)
        res = "1" if compare(face1, face2)[0] else "0"
        print(res)
        return jsonify({'success': res})
    except Exception as ex:
        print(ex)
        return jsonify({'success': False})

regotp_s = {}

@app.route("/sendOTP", methods=["POST"])
def genOTP():
    uname = request.form['uname']
    try:
        regotp_s.update({uname: generateOTP(uname)})
        return jsonify({'success': True})
    except Exception as ex:
        print(ex)
        return jsonify({'success': False})

@app.route("/register", methods=["POST"])
def register():
    uname = request.form['uname']
    pswd = hash(request.form['pswd'])
    fname = request.form['fname']
    otp = request.form['otp']
    if otp == str(regotp_s.get(uname)):
        del regotp_s[uname]
        try:
            private, public = generate_keys()
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO USER (FULLNAME, USERNAME, PASSWORD, AUTH_TYPE) VALUES (?, ?, ?, ?)", (fname, uname, pswd, 1))
            cursor.execute("INSERT INTO KEYMANAGER VALUES (?, ?, ?)", (uname, public, private))
            conn.commit()
            print(regotp_s)
            return jsonify({'success': True, 'redirect': url_for("home")})
        except Exception as ex:
            print(ex)
            return jsonify({'success': False, 'msg': "Registration failed", 'code': True})
    else:
        return jsonify({'success': False, 'msg': "Invalid OTP", 'code': False})



@app.route("/logout")
def logout():
    return jsonify({'redirect': url_for("log")})


@app.route("/getmessage", methods=["POST"])
def getmessage():
    user = request.form['user']
    recipient = request.form['recipient']
    print(user, recipient)
    conn = get_db_connection()
    res = conn.execute(
        """
        SELECT sender, message, datetime, reciever, mtype
        FROM message
        WHERE (sender=? AND reciever=?) OR (sender=? AND reciever=?)
        ORDER BY datetime ASC
        """,
        (user, recipient, recipient, user)
    ).fetchall()
    rs_set = []
    for i in res:
        try:
            msg = decrypt(i[1], genKey(user, recipient))
            rs_set.append([i[0], msg, i[2], i[3], i[4]])
        except Exception as ex:
            try:
                msg = decrypt(i[1], genKey(recipient, user))
                rs_set.append([i[0], msg, i[2], i[3], i[4]])
            except:
                pass
            pass
    return jsonify({'messages': rs_set})


@app.route("/upload", methods=["POST"])
def uploadfiles():
    try:
        uname = request.form["uname"]
        fname = request.form["fname"]
        file = request.files["file"]
        file.save(f"Saved\\{fname}")
        conn = get_db_connection()
        public = conn.execute("SELECT PUBLIC FROM KEYMANAGER WHERE USERNAME=?", (uname,)).fetchone()[0]
        enc = encrypt(f"Saved\\{fname}", public)
        url = upload(enc, ".".join(fname.split(".")[0:-1]), hash(uname))
        os.remove(f"Saved\\{fname}")
        cursor = conn.cursor()
        cursor.execute("INSERT INTO FILEMANAGER VALUES (?, ?, ?)", (uname, fname, url))
        conn.commit()
        return jsonify({'success': True})
    except Exception as ex:
        print(ex)
        return jsonify({'success': False})
    

@app.route("/changepassword", methods=["POST"])
def changepassword():
    print(request.form)
    user = request.form['user']
    cpswd = hash(request.form['cpswd'])
    npswd = hash(request.form['npswd'])
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE USER SET PASSWORD=? WHERE USERNAME=? AND PASSWORD=?", (npswd, user, cpswd))
        conn.commit()
        return jsonify({'success': cursor.rowcount > 0})
    except Exception as ex:
        print(ex)
        return jsonify({'success': False})



@app.route("/changeface", methods=["POST"])
def changeface():
    uname = request.form['uname']
    img = request.form['img']
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        face = extract_face(img)
        if face == 0 or len(face) == 0:
            return jsonify({'success': False, 'msg': "No face detected!"})
        else:
            data = b64encode(dumps(face)).decode('utf-8')
            cursor.execute("UPDATE USER SET FACE=? WHERE USERNAME=?", (data, uname))
            conn.commit()
            return jsonify({'success': True})
    except Exception as ex:
        print(ex)
        return jsonify({'success': False, 'msg': 'An error occured!'})


@app.route("/changeauth", methods=["POST"])
def authchange():
    uname = request.form['uname']
    auth = request.form['auth']
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE USER SET AUTH_TYPE=? WHERE USERNAME=?", (auth, uname))
    conn.commit()
    return jsonify({'success': True})
    

@app.route("/getdata", methods=["POST"])
def getdata():
    uname = request.form['uname']
    print(uname)
    conn = get_db_connection()
    res = conn.execute("SELECT FULLNAME, IMAGE, AUTH_TYPE FROM USER WHERE USERNAME=?", (uname,)).fetchall()
    image = res[0][1]
    if image == None:
        image = "https://icon-library.com/images/no-profile-picture-icon/no-profile-picture-icon-15.jpg"
    return jsonify({'auth': res[0][2], 'name': res[0][0], 'image': image})


@app.route("/changedp", methods=["POST"])
def changedp():
    try:
        uname = request.form['uname']
        image = request.form["image"]

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE USER SET IMAGE = ? WHERE USERNAME = ?", (image, uname))
        conn.commit()
        return jsonify({'success': True})
    except Exception as ex:
        print(ex)
        return jsonify({'success': False})
    

@app.route("/search", methods=["POST"])
def searchfrnd():
    try:
        uname = request.form['uname']
        squery = request.form["squery"]
        print(uname, squery)
        conn = get_db_connection()
        cursor = conn.cursor()
        res = cursor.execute("SELECT FULLNAME, USERNAME, IMAGE FROM USER WHERE USERNAME=?", (squery,)).fetchone()
        conn.commit()
        return jsonify({'success': True, 'name': res[0], 'email': res[1], 'image': res[2]})
    except Exception as ex:
        print(ex)
        return jsonify({'success': False})


@app.route("/getfrnds", methods=["POST"])
def getfrnds():
    try:
        uname = request.form['uname']
        conn = get_db_connection()
        cursor = conn.cursor()
        res = cursor.execute("SELECT FULLNAME, USERNAME, IMAGE FROM USER WHERE USERNAME <> ?", (uname,)).fetchall()
        conn.commit()
        data = [[row['FULLNAME'], row['USERNAME'], row['IMAGE']] for row in res]
        return jsonify({'success': True, 'data': data})
    except Exception as ex:
        print(ex)
        return jsonify({'success': False})


@app.route("/recentchats", methods=["POST"])
def recentchats():
    try:
        uname = request.form['uname']
        conn = get_db_connection()
        cursor = conn.cursor()
        rows = cursor.execute(
            """
            SELECT
                CASE
                    WHEN sender = ? THEN reciever
                    ELSE sender
                END AS other_user,
                MAX(datetime) AS last_message_at
            FROM message
            WHERE sender = ? OR reciever = ?
            GROUP BY other_user
            ORDER BY last_message_at DESC
            """,
            (uname, uname, uname)
        ).fetchall()

        data = []
        for row in rows:
            other = row["other_user"]
            user_row = cursor.execute(
                "SELECT FULLNAME, USERNAME, IMAGE FROM USER WHERE USERNAME=?",
                (other,)
            ).fetchone()
            if user_row:
                data.append([
                    user_row["FULLNAME"],
                    user_row["USERNAME"],
                    user_row["IMAGE"],
                    row["last_message_at"],
                ])

        return jsonify({"success": True, "data": data})
    except Exception as ex:
        print(ex)
        return jsonify({"success": False, "data": []})

@app.route("/sendotp2", methods=["POST"])
def sendotp2():
    user = request.form["uname"]
    return str(generateOTP(user)) 


@app.route("/changepassword2", methods=["POST"])
def changepassword2():
    try:
        uname = request.form["uname"]
        pswd = hash(request.form['pswd1'])

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE USER SET PASSWORD = ? WHERE USERNAME = ?", (pswd, uname))
        conn.commit()

        return jsonify({'success': True})
    except Exception as ex:
        print(ex) 
        return jsonify({'success': False})
    

if __name__ == '__main__':
    socketio.run(app, debug=True)
