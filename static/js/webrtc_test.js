(function(){
  // Simple WebRTC test client that uses the server's Socket.IO signaling
  const socket = io();
  const logEl = document.getElementById('log');
  const usernameInput = document.getElementById('username');
  const recipientInput = document.getElementById('recipient');
  const connectBtn = document.getElementById('connectBtn');
  const callBtn = document.getElementById('callBtn');
  const hangupBtn = document.getElementById('hangupBtn');
  const acceptBtn = document.getElementById('acceptBtn');
  const declineBtn = document.getElementById('declineBtn');
  const incomingDiv = document.getElementById('incoming');
  const incCallerSpan = document.getElementById('incCaller');
  const localVideo = document.getElementById('localVideo');
  const remoteVideo = document.getElementById('remoteVideo');
  const remoteAudio = document.getElementById('remoteAudio');
  const callTypeSelect = document.getElementById('call_type');
  
  // Initially hide video elements for audio calls
  localVideo.style.display = 'none';
  remoteVideo.style.display = 'none';

  let pc = null;
  let localStream = null;
  let callId = null;
  let remoteUsername = null;
  let myUsername = null;
  let isConnecting = false;
  let connectionTimeout = null;
  const callStatus = document.getElementById('callStatus');

  // Update call status display
  function updateStatus(message, state) {
    callStatus.textContent = message;
    callStatus.className = 'status ' + state;
  }

  function log(...args){
    console.log(...args);
    logEl.textContent += args.map(a=> typeof a === 'object' ? JSON.stringify(a,null,2) : String(a)).join(' ') + '\n';
    logEl.scrollTop = logEl.scrollHeight;
  }

  connectBtn.onclick = async () => {
    myUsername = usernameInput.value.trim();
    if(!myUsername){ alert('Enter username'); return }
    socket.emit('login', {username: myUsername});
    log('Emitted login for', myUsername);
    connectBtn.disabled = true;
    callBtn.disabled = false;
  };

  callBtn.onclick = async () => {
    remoteUsername = recipientInput.value.trim();
    if(!remoteUsername){ alert('Enter recipient'); return }
    
    try {
      updateStatus('Starting media devices...', 'connecting');
      
      // Get user media BEFORE sending call request
      await startLocalMedia(callTypeSelect.value === 'video');
      
      callId = Math.random().toString(36).slice(2,10);
      const call_type = callTypeSelect.value;
      
      updateStatus('Calling ' + remoteUsername + '...', 'connecting');
      
      socket.emit('video_call_request', {
        caller: myUsername,
        recipient: remoteUsername,
        call_id: callId,
        call_type
      });
      log('Sent video_call_request', {caller: myUsername, recipient: remoteUsername, callId, call_type});
      
      // Show connecting UI
      callBtn.disabled = true;
      hangupBtn.disabled = false;
      
      // Set connection timeout
      isConnecting = true;
      if (connectionTimeout) clearTimeout(connectionTimeout);
      connectionTimeout = setTimeout(() => {
        if(isConnecting) {
          updateStatus('Call failed to connect', 'failed');
          log('Call connection timeout');
          hangupBtn.onclick();
          alert('Call failed to connect. Please try again.');
        }
      }, 30000); // 30 second timeout
    } catch(e) {
      updateStatus('Failed to access media devices', 'failed');
      log('Error starting call:', e);
      alert('Could not start camera/microphone: ' + e.message);
    }
  };

  hangupBtn.onclick = () => {
    // Clear any pending timeouts
    if(connectionTimeout) {
      clearTimeout(connectionTimeout);
      connectionTimeout = null;
    }
    isConnecting = false;

    // Close and cleanup WebRTC
    if(pc){
      pc.getSenders().forEach(s => { try{ pc.removeTrack(s); }catch(e){} });
      pc.close();
      pc = null;
    }

    // Stop all media tracks
    if(localStream){
      localStream.getTracks().forEach(t => {
        t.stop();
        try {
          localStream.removeTrack(t);
        } catch(e) {}
      });
      localStream = null;
    }

    // Clear video elements
    localVideo.srcObject = null;
    remoteVideo.srcObject = null;
    remoteAudio.srcObject = null;
    
    // Hide video elements for audio calls
    localVideo.style.display = 'none';
    remoteVideo.style.display = 'none';

    // Send end call signal
    socket.emit('video_call_end', {
      call_id: callId,
      caller: myUsername,
      recipient: remoteUsername
    });
    
    // Update UI
    updateStatus('Call ended', '');
    log('Call ended');
    hangupBtn.disabled = true;
    callBtn.disabled = false;
  };

  acceptBtn.onclick = async () => {
    incomingDiv.style.display = 'none';
    // Accepting is a user gesture -> safe to call getUserMedia and play audio
    await startLocalMedia(callTypeSelect.value === 'video');
    socket.emit('video_call_answer', {answer: 'accept', call_id: callId, caller: incCallerSpan.textContent, recipient: myUsername, call_type: callTypeSelect.value});
    log('Sent accept for call', callId);
  };
  declineBtn.onclick = () => {
    incomingDiv.style.display = 'none';
    socket.emit('video_call_answer', {answer: 'decline', call_id: callId, caller: incCallerSpan.textContent, recipient: myUsername});
    log('Sent decline');
  };

  async function startLocalMedia(withVideo){
    try{
      localStream = await navigator.mediaDevices.getUserMedia({audio:true, video: withVideo});
      localVideo.srcObject = localStream;
      // Create RTCPeerConnection now (if not yet created)
      if(!pc) createPeerConnection();
      // Add local tracks
      localStream.getTracks().forEach(track => pc.addTrack(track, localStream));
      // enable hangup
      hangupBtn.disabled = false;
      callBtn.disabled = true;
    }catch(e){
      log('getUserMedia failed', e);
      alert('getUserMedia failed: ' + e.message);
    }
  }

  function createPeerConnection(){
    const config = {iceServers:[{urls: 'stun:stun.l.google.com:19302'}]};
    pc = new RTCPeerConnection(config);

    pc.onicecandidate = e => {
      if(e.candidate){
        log('onicecandidate', e.candidate);
        socket.emit('webrtc_ice_candidate', {candidate: e.candidate, recipient: remoteUsername, call_id: callId, from: myUsername});
      }
    };

    // Handle incoming tracks
    pc.ontrack = e => {
      log('Received remote track:', e.track.kind);
      const stream = e.streams[0];
      
      if(e.track.kind === 'video') {
        remoteVideo.srcObject = stream;
        remoteVideo.style.display = callTypeSelect.value === 'video' ? 'block' : 'none';
      } else if(e.track.kind === 'audio') {
        remoteAudio.srcObject = stream;
      }

      // Ensure audio/video plays (after user gesture)
      remoteAudio.play().catch(e => log('Audio play error:', e));
      if(e.track.kind === 'video') {
        remoteVideo.play().catch(e => log('Video play error:', e));
      }
      
      // Update status if tracks are flowing
      if(pc.iceConnectionState === 'connected' || pc.iceConnectionState === 'completed') {
        updateStatus('Connected', 'connected');
        isConnecting = false;
        if(connectionTimeout) {
          clearTimeout(connectionTimeout);
          connectionTimeout = null;
        }
      }
    };

    pc.onconnectionstatechange = ()=> log('pc connectionState:', pc.connectionState);
    pc.oniceconnectionstatechange = ()=> log('pc iceConnectionState:', pc.iceConnectionState);
  }

  // Signaling handlers
  socket.on('connect', ()=> log('socket connected'));
  socket.on('disconnect', ()=> log('socket disconnected'));

  socket.on('video_call_incoming', data => {
    log('Incoming call', data);
    callId = data.call_id;
    incCallerSpan.textContent = data.caller;
    // set recipient input so ICE/offer routing works
    recipientInput.value = data.caller;
    // show accept/decline
    incomingDiv.style.display = 'block';
  });

  socket.on('video_call_accepted', async data => {
    log('Call accepted by recipient', data);
    // Caller should create offer now. Caller must start local media first (user gesture). Ask user to allow microphone.
    await startLocalMedia(data.call_type === 'video');
    if(!pc) createPeerConnection();
    const offer = await pc.createOffer();
    await pc.setLocalDescription(offer);
    socket.emit('webrtc_offer', {offer: pc.localDescription, recipient: remoteUsername || recipientInput.value, call_id: callId, caller: myUsername});
    log('Sent webrtc_offer');
  });

  socket.on('video_call_declined', data => {
    log('Call declined', data);
    alert('Call declined');
  });

  socket.on('webrtc_offer', async data => {
    log('Received webrtc_offer', data);
    // Save caller/recipient
    remoteUsername = data.caller;
    // Ensure local media ready (must be user gesture) - if not already asked, prompt
    if(!localStream){
      await startLocalMedia(callTypeSelect.value === 'video');
    }
    if(!pc) createPeerConnection();
    const desc = new RTCSessionDescription(data.offer);
    await pc.setRemoteDescription(desc);
    const answer = await pc.createAnswer();
    await pc.setLocalDescription(answer);
    socket.emit('webrtc_answer', {answer: pc.localDescription, call_id: data.call_id, caller: data.caller, recipient: myUsername});
    log('Sent webrtc_answer');
  });

  socket.on('webrtc_answer', async data => {
    log('Received webrtc_answer', data);
    if(!pc) createPeerConnection();
    const desc = new RTCSessionDescription(data.answer);
    await pc.setRemoteDescription(desc);
  });

  socket.on('webrtc_ice_candidate', async data => {
    log('Received ICE candidate', data);
    try{
      if(pc && data.candidate){
        await pc.addIceCandidate(new RTCIceCandidate(data.candidate));
      }
    }catch(e){ log('addIceCandidate error', e); }
  });

})();
