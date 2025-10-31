# 🚀 How to Run the MultiModal Content Filtration & Secure Communication System

## 📋 Prerequisites

### **System Requirements**
- Python 3.7 or higher
- Modern web browser (Chrome, Firefox, Safari, Edge)
- Camera and microphone access
- Stable internet connection
- HTTPS enabled (for video calling)

### **Python Dependencies**
The system requires several Python packages. Install them using pip:

```bash
pip install flask
pip install tensorflow
pip install numpy
pip install flask-socketio
pip install requests
pip install pycryptodome
pip install eciespy
pip install face-recognition
```

## 🛠️ Setup Instructions

### **Step 1: Install Dependencies**
```bash
# Install all required packages
pip install -r requirements.txt

# If you encounter issues with face-recognition, try:
pip install cmake
pip install dlib
pip install face-recognition
```

### **Step 2: Database Setup**
The video calling system requires additional database tables:

```bash
# Run the database setup script
python create_video_call_table.py
```

### **Step 3: Verify File Structure**
Ensure you have the following key files:
- ✅ `app.py` - Main Flask application
- ✅ `requirements.txt` - Python dependencies
- ✅ `assets/db/chatlink.db` - SQLite database
- ✅ `templates/home.html` - Web interface
- ✅ `static/style2.css` - Styling
- ✅ `create_video_call_table.py` - Database setup

## 🚀 Running the Application

### **Method 1: Direct Python Execution**
```bash
# Navigate to the project directory
cd "E:\pic\MultiModal Content Filteration & Secure COmmunication System - 85%\MultiModal Content Filteration & Secure COmmunication System - 85%"

# Run the application
python app.py
```

### **Method 2: Using Flask Run**
```bash
# Set Flask environment variables
set FLASK_APP=app.py
set FLASK_ENV=development

# Run the application
flask run
```

## 🌐 Accessing the Application

### **Local Access**
1. **Open your web browser**
2. **Navigate to**: `http://localhost:5000` or `http://127.0.0.1:5000`
3. **Login** with your credentials
4. **Start using** the secure communication system

### **HTTPS Setup (Required for Video Calls)**
For video calling to work properly, you need HTTPS. Here are options:

#### **Option 1: Use ngrok (Recommended for Testing)**
```bash
# Install ngrok
# Download from https://ngrok.com/

# Run your Flask app
python app.py

# In another terminal, run ngrok
ngrok http 5000
```

#### **Option 2: Use Flask with SSL**
```bash
# Generate SSL certificates (self-signed for testing)
# Then run with SSL
python app.py --ssl
```

## 🎯 Using the System

### **1. Registration/Login**
- **Register**: Create a new account with email verification
- **Login**: Use your credentials
- **Authentication**: Choose between Basic, 2FA, or 3FA

### **2. Secure Messaging**
- **Select Contact**: Choose from your friend list
- **Send Messages**: Text messages with content filtering
- **Share Files**: Images and files with security scanning
- **Real-time Chat**: Instant messaging with WebSocket

### **3. Video Calling (New Feature!)**
- **Start Video Call**: Click the video button (📹) in chat
- **Start Audio Call**: Click the phone button (📞) in chat
- **Call Controls**: Mute, video toggle, end call
- **Call Duration**: Real-time timer display

## 🔧 Troubleshooting

### **Common Issues**

#### **1. Port Already in Use**
```bash
# Kill process using port 5000
netstat -ano | findstr :5000
taskkill /PID <PID_NUMBER> /F

# Or use a different port
python app.py --port 5001
```

#### **2. Database Issues**
```bash
# Recreate database tables
python create_video_call_table.py
```

#### **3. Video Call Issues**
- **Check HTTPS**: Video calls require HTTPS
- **Browser Permissions**: Allow camera/microphone access
- **Firewall**: Ensure ports are not blocked

#### **4. Dependencies Issues**
```bash
# Update pip
python -m pip install --upgrade pip

# Install specific packages
pip install --upgrade flask flask-socketio
```

### **Browser Requirements for Video Calls**
- **Chrome 56+** (Recommended)
- **Firefox 52+**
- **Safari 11+**
- **Edge 79+**
- **HTTPS Required** for camera/microphone access

## 📱 Mobile Access

### **Mobile Browser Support**
- **iOS Safari**: Full support
- **Android Chrome**: Full support
- **Mobile Firefox**: Full support
- **Responsive Design**: Optimized for mobile devices

### **Mobile Video Calling**
- **Touch Controls**: Mobile-friendly interface
- **Camera Switching**: Front/back camera support
- **Orientation**: Automatic orientation handling
- **Mobile UI**: Optimized for small screens

## 🔒 Security Features

### **Content Filtering**
- **Hate Speech Detection**: AI-powered text analysis
- **Malicious URL Detection**: URL security scanning
- **Nudity Detection**: Image content filtering
- **Face Recognition**: Biometric authentication

### **Encryption**
- **Message Encryption**: End-to-end encrypted messages
- **Video Call Encryption**: WebRTC encrypted streams
- **Key Management**: RSA key pairs for each user
- **Secure Storage**: Encrypted database storage

## 🎉 Success Indicators

### **Application Running Successfully**
- ✅ Console shows "Running on http://127.0.0.1:5000"
- ✅ No error messages in terminal
- ✅ Web browser loads the login page
- ✅ Database tables created successfully

### **Video Calling Working**
- ✅ Video call buttons visible in chat interface
- ✅ Camera/microphone permissions granted
- ✅ WebRTC connection established
- ✅ Video streams displaying correctly

## 🆘 Getting Help

### **If You Encounter Issues**
1. **Check Console**: Look for error messages
2. **Verify Dependencies**: Ensure all packages are installed
3. **Check Browser**: Use supported browser with HTTPS
4. **Database**: Run the database setup script
5. **Permissions**: Allow camera/microphone access

### **Common Solutions**
- **Restart Application**: Stop and restart the Flask app
- **Clear Browser Cache**: Refresh browser cache
- **Check Firewall**: Ensure ports are not blocked
- **Update Dependencies**: Update Python packages

## 🎯 Next Steps

Once the application is running:
1. **Create User Accounts**: Register new users
2. **Test Messaging**: Send secure messages
3. **Test Video Calls**: Try video calling feature
4. **Explore Features**: Discover all security features
5. **Mobile Testing**: Test on mobile devices

**🚀 Your secure communication system with video calling is ready to use!**

