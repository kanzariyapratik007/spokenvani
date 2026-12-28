(() => {
  const cfg = window.SV_MEET_CONFIG;
  if (!cfg || !cfg.isLive) return;

  const peerId = (crypto.randomUUID ? crypto.randomUUID() : 'peer-' + Math.random().toString(36).slice(2, 11));
  const videoGrid = document.getElementById('svVideoGrid');
  const localVideo = document.getElementById('svLocalVideo');
  const localCamOff = document.getElementById('svLocalCamOff');
  const micBtn = document.getElementById('btnToggleMic');
  const camBtn = document.getElementById('btnToggleCam');
  const shareBtn = document.getElementById('btnShareScreen');
  const handBtn = document.getElementById('btnRaiseHand');
  const fullBtn = document.getElementById('btnFullscreen');
  const sidebarBtn = document.getElementById('btnToggleSidebar');
  const chatForm = document.getElementById('svChatForm');
  const chatInput = document.getElementById('svChatInput');
  const chatFeed = document.getElementById('svChatFeed');
  const peopleList = document.getElementById('svPeopleList');
  const peerCountBadge = document.getElementById('svPeerCount');

  let localStream = null;
  let screenStream = null;
  let micOn = true;
  let camOn = true;
  let screenOn = false;
  let handRaised = false;
  let lastMsgId = 0;
  let lastStrokeId = 0;
  const allStrokes = [];

  const pcs = new Map();
  const pendingIce = new Map();
  const outgoingSignals = [];
  const iceConfig = {
    iceServers: [
      { urls: 'stun:stun.l.google.com:19302' },
      { urls: 'stun:stun1.l.google.com:19302' },
      {
        urls: 'turn:openrelay.metered.ca:80',
        username: 'openrelayproject',
        credential: 'openrelayproject'
      },
      {
        urls: 'turn:openrelay.metered.ca:443',
        username: 'openrelayproject',
        credential: 'openrelayproject'
      }
    ]
  };

  const audioConstraints = {
    echoCancellation: true,
    noiseSuppression: true,
    autoGainControl: true
  };

  async function initMedia() {
    try {
      localStream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 1280 }, height: { ideal: 720 } },
        audio: audioConstraints
      });
      localVideo.srcObject = localStream;
      localCamOff.style.display = 'none';
    } catch (err) {
      try {
        localStream = await navigator.mediaDevices.getUserMedia({ video: false, audio: audioConstraints });
        camOn = false;
        localCamOff.style.display = 'grid';
        updateControlButtons();
      } catch (e2) {
        micOn = false;
        camOn = false;
        localCamOff.style.display = 'grid';
        updateControlButtons();
      }
    }
  }

  function updateControlButtons() {
    if (micBtn) {
      micBtn.classList.toggle('off', !micOn);
      micBtn.querySelector('span').textContent = micOn ? 'Mic On' : 'Muted';
    }
    if (camBtn) {
      camBtn.classList.toggle('off', !camOn);
      camBtn.querySelector('span').textContent = camOn ? 'Cam On' : 'Cam Off';
    }
    if (handBtn) {
      handBtn.classList.toggle('active-hand', handRaised);
    }
    const localTile = document.getElementById('svLocalTile');
    if (localTile) {
      const handTag = localTile.querySelector('.tile-hand');
      if (handTag) handTag.style.display = handRaised ? 'inline-flex' : 'none';
    }
  }

  function updateGridColumns() {
    const tiles = videoGrid.querySelectorAll('.sv-video-tile');
    const pinnedTile = videoGrid.querySelector('.sv-video-tile.pinned');
    videoGrid.classList.toggle('has-pinned', !!pinnedTile);
    if (pinnedTile || tiles.length <= 1) {
      videoGrid.style.gridTemplateColumns = '1fr';
    } else if (tiles.length === 2) {
      videoGrid.style.gridTemplateColumns = 'repeat(2, 1fr)';
    } else if (tiles.length <= 4) {
      videoGrid.style.gridTemplateColumns = 'repeat(2, 1fr)';
    } else {
      videoGrid.style.gridTemplateColumns = 'repeat(3, 1fr)';
    }
  }

  function togglePinTile(tile) {
    const wasPinned = tile.classList.contains('pinned');
    videoGrid.querySelectorAll('.sv-video-tile').forEach((t) => {
      t.classList.remove('pinned');
      const btn = t.querySelector('.sv-tile-pin-btn');
      if (btn) btn.textContent = '⤢ Focus';
    });
    if (!wasPinned) {
      tile.classList.add('pinned');
      const btn = tile.querySelector('.sv-tile-pin-btn');
      if (btn) btn.textContent = '⤡ Grid';
    }
    updateGridColumns();
  }

  function attachTileActions(tile) {
    tile.addEventListener('dblclick', () => togglePinTile(tile));
    const pinBtn = tile.querySelector('.sv-tile-pin-btn');
    if (pinBtn) {
      pinBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        togglePinTile(tile);
      });
    }
    const fsBtn = tile.querySelector('.sv-tile-fs-btn');
    if (fsBtn) {
      fsBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        if (document.fullscreenElement === tile) {
          document.exitFullscreen().catch(() => {});
        } else {
          tile.requestFullscreen().catch(() => {});
        }
      });
    }
  }

  const localTileEl = document.getElementById('svLocalTile');
  if (localTileEl) attachTileActions(localTileEl);

  function getOrCreateRemoteTile(remotePeer) {
    let tile = document.getElementById('tile-' + remotePeer.peer_id);
    if (!tile) {
      tile = document.createElement('div');
      tile.className = 'sv-video-tile';
      tile.id = 'tile-' + remotePeer.peer_id;
      tile.innerHTML = `
        <video autoplay playsinline muted></video>
        <audio autoplay playsinline></audio>
        <div class="sv-tile-actions">
          <button type="button" class="sv-tile-pin-btn" title="Enlarge this screen">⤢ Focus</button>
          <button type="button" class="sv-tile-fs-btn" title="Fullscreen this screen">⛶ Full</button>
        </div>
        <div class="sv-cam-off" style="display:none;">
          <div class="sv-avatar-lg">${(remotePeer.display_name || 'L').slice(0, 1).toUpperCase()}</div>
        </div>
        <div class="sv-tile-meta">
          <span class="sv-tile-name">${escapeHtml(remotePeer.display_name)}</span>
          <span class="sv-tile-badges">
            <span class="tile-hand" style="display:none;">✋ Hand</span>
            <span class="tile-mic">${remotePeer.mic_on ? '🎙' : '🔇'}</span>
          </span>
        </div>
      `;
      videoGrid.appendChild(tile);
      attachTileActions(tile);
      updateGridColumns();
    }
    const vid = tile.querySelector('video');
    const hasLiveVideo = vid && vid.srcObject && vid.srcObject.getVideoTracks().some((t) => t.readyState === 'live' && !t.muted);
    const camOffDiv = tile.querySelector('.sv-cam-off');
    if (camOffDiv) {
      camOffDiv.style.display = (remotePeer.cam_on || hasLiveVideo) ? 'none' : 'grid';
    }
    const handEl = tile.querySelector('.tile-hand');
    if (handEl) handEl.style.display = remotePeer.hand_raised ? 'inline-flex' : 'none';
    const micEl = tile.querySelector('.tile-mic');
    if (micEl) micEl.textContent = remotePeer.mic_on ? '🎙' : '🔇';
    return tile;
  }

  function createPeerConnection(remotePeerId) {
    if (pcs.has(remotePeerId)) return pcs.get(remotePeerId);
    const pc = new RTCPeerConnection(iceConfig);
    pcs.set(remotePeerId, pc);
    pendingIce.set(remotePeerId, []);

    if (localStream) {
      localStream.getTracks().forEach((track) => pc.addTrack(track, localStream));
    }
    if (!pc.getSenders().some((s) => s.track && s.track.kind === 'video')) {
      pc.addTransceiver('video', { direction: 'sendrecv' });
    }
    if (!pc.getSenders().some((s) => s.track && s.track.kind === 'audio')) {
      pc.addTransceiver('audio', { direction: 'sendrecv' });
    }
    if (screenStream) {
      const sTrack = screenStream.getVideoTracks()[0];
      if (sTrack) {
        const vt = pc.getTransceivers().find((t) => t.receiver && t.receiver.track && t.receiver.track.kind === 'video');
        if (vt && vt.sender) vt.sender.replaceTrack(sTrack);
      }
      const sAudio = screenStream.getAudioTracks()[0];
      if (sAudio) {
        pc.addTrack(sAudio, screenStream);
      }
    }

    pc.onicecandidate = (e) => {
      if (e.candidate) {
        outgoingSignals.push({
          target_peer_id: remotePeerId,
          signal_type: 'ice',
          payload: e.candidate.toJSON()
        });
      }
    };

    pc.ontrack = (e) => {
      const tile = document.getElementById('tile-' + remotePeerId);
      if (!tile) return;

      if (e.track.kind === 'video') {
        const vid = tile.querySelector('video');
        if (vid) {
          const vStream = new MediaStream([e.track]);
          vid.srcObject = vStream;
          vid.play().catch(() => {});
          const camOffDiv = tile.querySelector('.sv-cam-off');
          if (camOffDiv) camOffDiv.style.display = 'none';
        }
      } else if (e.track.kind === 'audio') {
        let aud = tile.querySelector('audio');
        if (!aud) {
          aud = document.createElement('audio');
          aud.autoplay = true;
          aud.playsInline = true;
          tile.appendChild(aud);
        }
        if (!aud._svAudioStream) {
          aud._svAudioStream = new MediaStream();
          aud.srcObject = aud._svAudioStream;
        }
        if (!aud._svAudioStream.getTracks().some((t) => t.id === e.track.id)) {
          aud._svAudioStream.addTrack(e.track);
        }
        aud.muted = false;
        aud.volume = 1.0;
        aud.play().catch(() => {});
      }
    };

    pc.onconnectionstatechange = () => {
      if (['failed', 'closed'].includes(pc.connectionState)) {
        closePeer(remotePeerId);
      }
    };

    return pc;
  }

  async function flushPendingIce(remotePeerId, pc) {
    const queue = pendingIce.get(remotePeerId) || [];
    pendingIce.set(remotePeerId, []);
    for (const c of queue) {
      try {
        await pc.addIceCandidate(new RTCIceCandidate(c));
      } catch (err) {
        console.warn('Queued ICE error:', err);
      }
    }
  }

  async function renegotiateAll() {
    for (const [remotePeerId, pc] of pcs.entries()) {
      try {
        const offer = await pc.createOffer({ offerToReceiveAudio: true, offerToReceiveVideo: true });
        await pc.setLocalDescription(offer);
        outgoingSignals.push({
          target_peer_id: remotePeerId,
          signal_type: 'offer',
          payload: pc.localDescription.toJSON()
        });
      } catch (err) {
        console.warn('Renegotiate error:', err);
      }
    }
  }

  function closePeer(remotePeerId) {
    const pc = pcs.get(remotePeerId);
    if (pc) {
      pc.close();
      pcs.delete(remotePeerId);
    }
    pendingIce.delete(remotePeerId);
    const tile = document.getElementById('tile-' + remotePeerId);
    if (tile) {
      tile.remove();
      updateGridColumns();
    }
  }

  async function handleSignal(sig) {
    const fromId = sig.sender_peer_id;
    const pc = createPeerConnection(fromId);
    try {
      if (sig.signal_type === 'offer') {
        await pc.setRemoteDescription(new RTCSessionDescription(sig.payload));
        await flushPendingIce(fromId, pc);
        const answer = await pc.createAnswer();
        await pc.setLocalDescription(answer);
        outgoingSignals.push({
          target_peer_id: fromId,
          signal_type: 'answer',
          payload: pc.localDescription.toJSON()
        });
      } else if (sig.signal_type === 'answer') {
        if (pc.signalingState === 'have-local-offer') {
          await pc.setRemoteDescription(new RTCSessionDescription(sig.payload));
          await flushPendingIce(fromId, pc);
        }
      } else if (sig.signal_type === 'ice') {
        if (pc.remoteDescription && pc.remoteDescription.type) {
          await pc.addIceCandidate(new RTCIceCandidate(sig.payload));
        } else {
          const q = pendingIce.get(fromId) || [];
          q.push(sig.payload);
          pendingIce.set(fromId, q);
        }
      }
    } catch (err) {
      console.warn('WebRTC signal error:', err);
    }
  }

  async function connectNewPeers(peers) {
    const activeIds = new Set();
    for (const p of peers) {
      if (p.peer_id === peerId) continue;
      activeIds.add(p.peer_id);
      getOrCreateRemoteTile(p);

      if (!pcs.has(p.peer_id)) {
        const pc = createPeerConnection(p.peer_id);
        if (peerId > p.peer_id) {
          try {
            const offer = await pc.createOffer({ offerToReceiveAudio: true, offerToReceiveVideo: true });
            await pc.setLocalDescription(offer);
            outgoingSignals.push({
              target_peer_id: p.peer_id,
              signal_type: 'offer',
              payload: pc.localDescription.toJSON()
            });
          } catch (err) {
            console.warn('Offer error:', err);
          }
        }
      }
    }

    for (const existingId of [...pcs.keys()]) {
      if (!activeIds.has(existingId)) {
        closePeer(existingId);
      }
    }

    if (peerCountBadge) peerCountBadge.textContent = peers.length;
    if (peopleList) {
      peopleList.innerHTML = peers.map((p) => `
        <div class="sv-person-row">
          <span><strong>${escapeHtml(p.display_name)}</strong> <small>(${escapeHtml(p.role)})</small></span>
          <span>${p.hand_raised ? '✋ ' : ''}${p.mic_on ? '🎙' : '🔇'}</span>
        </div>
      `).join('');
    }
  }

  function appendMessages(msgs) {
    if (!msgs || !msgs.length || !chatFeed) return;
    for (const m of msgs) {
      if (m.id <= lastMsgId) continue;
      lastMsgId = m.id;
      const div = document.createElement('div');
      div.className = 'sv-chat-msg';
      div.innerHTML = `
        <div class="sv-chat-head"><strong>${escapeHtml(m.sender_name)}</strong><span>${m.created_at}</span></div>
        <div class="sv-chat-text">${escapeHtml(m.text)}</div>
      `;
      chatFeed.appendChild(div);
    }
    chatFeed.scrollTop = chatFeed.scrollHeight;
  }

  function escapeHtml(str) {
    return String(str || '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  async function joinRoom() {
    const res = await fetch(cfg.joinUrl, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        peer_id: peerId,
        display_name: cfg.displayName,
        role: cfg.role,
        mic_on: micOn,
        cam_on: camOn || screenOn
      })
    });
    const data = await res.json();
    if (data.ok) {
      appendMessages(data.messages);
      applyWhiteboardStrokes(data.strokes || [], false);
      await connectNewPeers(data.peers);
    }
  }

  async function syncLoop() {
    try {
      const batch = outgoingSignals.splice(0, outgoingSignals.length);
      const res = await fetch(cfg.syncUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          peer_id: peerId,
          mic_on: micOn,
          cam_on: camOn || screenOn,
          hand_raised: handRaised,
          last_msg_id: lastMsgId,
          last_stroke_id: lastStrokeId,
          outgoing_signals: batch
        })
      });
      const data = await res.json();
      if (data.ok) {
        if (!data.is_live) {
          if (cfg.isBreakout && cfg.parentRoomUrl) {
            window.location.href = cfg.parentRoomUrl;
          } else {
            window.location.reload();
          }
          return;
        }
        if (!cfg.isBreakout && data.assigned_breakout_url && !cfg.isHost) {
          window.location.href = data.assigned_breakout_url;
          return;
        }
        if (cfg.isBreakout && data.breakout_remaining_secs !== null) {
          updateBreakoutTimer(data.breakout_remaining_secs);
        }
        if (cfg.isHost && !cfg.isBreakout) {
          renderActiveBreakouts(data.active_breakouts || []);
        }
        await connectNewPeers(data.peers);
        for (const sig of data.signals || []) {
          await handleSignal(sig);
        }
        appendMessages(data.messages);
        applyWhiteboardStrokes(data.strokes || [], true);
      }
    } catch (err) {
      console.warn('Sync error:', err);
    }
  }

  if (micBtn) {
    micBtn.addEventListener('click', () => {
      micOn = !micOn;
      if (localStream) {
        localStream.getAudioTracks().forEach((t) => (t.enabled = micOn));
      }
      updateControlButtons();
    });
  }

  if (camBtn) {
    camBtn.addEventListener('click', () => {
      camOn = !camOn;
      if (localStream) {
        localStream.getVideoTracks().forEach((t) => (t.enabled = camOn));
      }
      localCamOff.style.display = (camOn || screenOn) ? 'none' : 'grid';
      updateControlButtons();
    });
  }

  if (handBtn) {
    handBtn.addEventListener('click', () => {
      handRaised = !handRaised;
      updateControlButtons();
    });
  }

  if (fullBtn) {
    fullBtn.addEventListener('click', () => {
      const pinned = videoGrid.querySelector('.sv-video-tile.pinned');
      const target = pinned || document.documentElement;
      if (!document.fullscreenElement) {
        target.requestFullscreen().catch(() => {});
        fullBtn.querySelector('span').textContent = 'Exit Full';
      } else {
        document.exitFullscreen().catch(() => {});
        fullBtn.querySelector('span').textContent = 'Fullscreen';
      }
    });
  }

  if (sidebarBtn) {
    sidebarBtn.addEventListener('click', () => {
      const grid = document.querySelector('.sv-room-grid');
      if (grid) {
        const hidden = grid.classList.toggle('sidebar-hidden');
        sidebarBtn.querySelector('span').textContent = hidden ? 'Show Chat' : 'Hide Chat';
      }
    });
  }

  async function stopScreenShare() {
    if (screenStream) {
      screenStream.getTracks().forEach((t) => t.stop());
      screenStream = null;
    }
    screenOn = false;
    if (localStream && localStream.getVideoTracks()[0]) {
      await replaceOrAddVideoTrack(localStream.getVideoTracks()[0]);
      localVideo.srcObject = localStream;
    }
    localCamOff.style.display = camOn ? 'none' : 'grid';
    if (shareBtn) shareBtn.classList.remove('active-share');
  }

  async function replaceOrAddVideoTrack(newTrack) {
    let addedNew = false;
    for (const pc of pcs.values()) {
      const videoTransceiver = pc.getTransceivers().find(
        (t) => (t.sender && t.sender.track && t.sender.track.kind === 'video') ||
               (t.receiver && t.receiver.track && t.receiver.track.kind === 'video')
      );
      if (videoTransceiver && videoTransceiver.sender) {
        await videoTransceiver.sender.replaceTrack(newTrack);
      } else {
        pc.addTrack(newTrack, screenStream || localStream);
        addedNew = true;
      }
    }
    if (addedNew) {
      await renegotiateAll();
    }
  }

  if (shareBtn) {
    shareBtn.addEventListener('click', async () => {
      if (screenStream) {
        await stopScreenShare();
        return;
      }
      try {
        screenStream = await navigator.mediaDevices.getDisplayMedia({
          video: { width: { ideal: 1920 }, height: { ideal: 1080 }, frameRate: { ideal: 30 } },
          audio: true
        });
        screenOn = true;
        const screenTrack = screenStream.getVideoTracks()[0];
        await replaceOrAddVideoTrack(screenTrack);

        const screenAudio = screenStream.getAudioTracks()[0];
        if (screenAudio) {
          for (const pc of pcs.values()) {
            pc.addTrack(screenAudio, screenStream);
          }
          await renegotiateAll();
        }

        localVideo.srcObject = screenStream;
        localCamOff.style.display = 'none';
        shareBtn.classList.add('active-share');
        screenTrack.onended = () => { stopScreenShare(); };
      } catch (err) {
        console.warn('Screen share cancelled');
      }
    });
  }

  if (chatForm) {
    chatForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const text = chatInput.value.trim();
      if (!text) return;
      chatInput.value = '';
      const res = await fetch(cfg.chatUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          sender_name: cfg.displayName,
          sender_role: cfg.role,
          text
        })
      });
      const data = await res.json();
      if (data.ok && data.message) {
        appendMessages([data.message]);
      }
    });
  }

  // =========================================================================
  // SpokenVani Real-Time Collaborative Whiteboard
  // =========================================================================
  const wbBtn = document.getElementById('btnWhiteboard');
  const wbPanel = document.getElementById('svWhiteboardPanel');
  const wbCloseBtn = document.getElementById('wbCloseBtn');
  const wbCanvas = document.getElementById('svWhiteboardCanvas');
  const wbColorPicker = document.getElementById('wbColorPicker');
  const wbPenSize = document.getElementById('wbPenSize');
  const wbEraserBtn = document.getElementById('wbEraserBtn');
  const wbClearBtn = document.getElementById('wbClearBtn');
  const wbSaveBtn = document.getElementById('wbSaveBtn');
  const roomStage = document.getElementById('svRoomStage');

  let wbCtx = wbCanvas ? wbCanvas.getContext('2d') : null;
  let wbColor = '#182B28';
  let wbEraser = false;
  let isDrawing = false;
  let currentPoints = [];

  function setWhiteboardOpen(open) {
    if (!wbPanel || !roomStage) return;
    wbPanel.classList.toggle('open', open);
    roomStage.classList.toggle('wb-open', open);
    if (wbBtn) wbBtn.classList.toggle('active-wb', open);
    if (open) resizeWhiteboard();
  }

  function resizeWhiteboard() {
    if (!wbCanvas || !wbCtx) return;
    const rect = wbCanvas.parentElement.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return;
    wbCanvas.width = rect.width;
    wbCanvas.height = rect.height;
    wbCtx.fillStyle = '#FFFFFF';
    wbCtx.fillRect(0, 0, wbCanvas.width, wbCanvas.height);
    allStrokes.forEach((st) => drawStrokeOnCanvas(st));
  }

  function drawStrokeOnCanvas(st) {
    if (!wbCtx || !wbCanvas) return;
    if (st.stroke_type === 'clear') {
      wbCtx.fillStyle = '#FFFFFF';
      wbCtx.fillRect(0, 0, wbCanvas.width, wbCanvas.height);
      return;
    }
    const pts = st.points || [];
    if (pts.length < 1) return;
    wbCtx.strokeStyle = st.color || '#182B28';
    wbCtx.lineWidth = st.size || 4;
    wbCtx.lineCap = 'round';
    wbCtx.lineJoin = 'round';
    wbCtx.beginPath();
    wbCtx.moveTo(pts[0].x * wbCanvas.width, pts[0].y * wbCanvas.height);
    for (let i = 1; i < pts.length; i++) {
      wbCtx.lineTo(pts[i].x * wbCanvas.width, pts[i].y * wbCanvas.height);
    }
    if (pts.length === 1) {
      wbCtx.lineTo(pts[0].x * wbCanvas.width + 0.1, pts[0].y * wbCanvas.height + 0.1);
    }
    wbCtx.stroke();
  }

  function applyWhiteboardStrokes(strokes, autoOpenOnNew) {
    if (!strokes || !strokes.length) return;
    let added = false;
    let hasNewDraw = false;
    for (const st of strokes) {
      if (st.id <= lastStrokeId) continue;
      lastStrokeId = st.id;
      if (st.stroke_type === 'clear') {
        allStrokes.length = 0;
      } else {
        hasNewDraw = true;
      }
      allStrokes.push(st);
      drawStrokeOnCanvas(st);
      added = true;
    }
    if (added && autoOpenOnNew && hasNewDraw && wbPanel && !wbPanel.classList.contains('open')) {
      setWhiteboardOpen(true);
    }
  }

  function getNormPoint(e) {
    const rect = wbCanvas.getBoundingClientRect();
    const clientX = e.touches ? e.touches[0].clientX : e.clientX;
    const clientY = e.touches ? e.touches[0].clientY : e.clientY;
    return {
      x: Math.max(0, Math.min(1, (clientX - rect.left) / rect.width)),
      y: Math.max(0, Math.min(1, (clientY - rect.top) / rect.height))
    };
  }

  if (wbBtn) wbBtn.addEventListener('click', () => setWhiteboardOpen(!wbPanel.classList.contains('open')));
  if (wbCloseBtn) wbCloseBtn.addEventListener('click', () => setWhiteboardOpen(false));

  document.querySelectorAll('.sv-color-swatch').forEach((sw) => {
    sw.addEventListener('click', () => {
      wbEraser = false;
      if (wbEraserBtn) wbEraserBtn.classList.remove('active');
      document.querySelectorAll('.sv-color-swatch').forEach((s) => s.classList.remove('active'));
      sw.classList.add('active');
      wbColor = sw.dataset.color;
      if (wbColorPicker) wbColorPicker.value = wbColor;
    });
  });

  if (wbColorPicker) {
    wbColorPicker.addEventListener('input', (e) => {
      wbEraser = false;
      if (wbEraserBtn) wbEraserBtn.classList.remove('active');
      document.querySelectorAll('.sv-color-swatch').forEach((s) => s.classList.remove('active'));
      wbColor = e.target.value;
    });
  }

  if (wbEraserBtn) {
    wbEraserBtn.addEventListener('click', () => {
      wbEraser = !wbEraser;
      wbEraserBtn.classList.toggle('active', wbEraser);
    });
  }

  if (wbClearBtn) {
    wbClearBtn.addEventListener('click', async () => {
      allStrokes.length = 0;
      drawStrokeOnCanvas({ stroke_type: 'clear' });
      const res = await fetch(cfg.whiteboardUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ stroke_type: 'clear' })
      });
      const data = await res.json();
      if (data.ok && data.id) lastStrokeId = Math.max(lastStrokeId, data.id);
    });
  }

  if (wbSaveBtn && wbCanvas) {
    wbSaveBtn.addEventListener('click', () => {
      const a = document.createElement('a');
      a.download = `SpokenVani-Whiteboard-${cfg.roomCode}.png`;
      a.href = wbCanvas.toDataURL('image/png');
      a.click();
    });
  }

  if (wbCanvas) {
    const startDraw = (e) => {
      isDrawing = true;
      currentPoints = [getNormPoint(e)];
    };
    const moveDraw = (e) => {
      if (!isDrawing) return;
      if (e.touches) e.preventDefault();
      const pt = getNormPoint(e);
      const prev = currentPoints[currentPoints.length - 1];
      currentPoints.push(pt);
      const activeColor = wbEraser ? '#FFFFFF' : wbColor;
      const activeSize = wbEraser ? 22 : parseInt(wbPenSize ? wbPenSize.value : 4, 10);
      drawStrokeOnCanvas({ stroke_type: 'draw', color: activeColor, size: activeSize, points: [prev, pt] });
    };
    const endDraw = async () => {
      if (!isDrawing) return;
      isDrawing = false;
      if (!currentPoints.length) return;
      const activeColor = wbEraser ? '#FFFFFF' : wbColor;
      const activeSize = wbEraser ? 22 : parseInt(wbPenSize ? wbPenSize.value : 4, 10);
      const st = { stroke_type: 'draw', color: activeColor, size: activeSize, points: currentPoints };
      allStrokes.push(st);
      currentPoints = [];
      const res = await fetch(cfg.whiteboardUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(st)
      });
      const data = await res.json();
      if (data.ok && data.id) lastStrokeId = Math.max(lastStrokeId, data.id);
    };

    wbCanvas.addEventListener('mousedown', startDraw);
    wbCanvas.addEventListener('mousemove', moveDraw);
    window.addEventListener('mouseup', endDraw);
    wbCanvas.addEventListener('touchstart', startDraw, { passive: true });
    wbCanvas.addEventListener('touchmove', moveDraw, { passive: false });
    window.addEventListener('touchend', endDraw);
    window.addEventListener('resize', () => { if (wbPanel && wbPanel.classList.contains('open')) resizeWhiteboard(); });
  }

  // =========================================================================
  // Breakout Rooms (Trainer Controls + Live Countdown)
  // =========================================================================
  const boTimerBadge = document.getElementById('svBreakoutTimerBadge');
  const boForm = document.getElementById('svBreakoutForm');
  const boStatus = document.getElementById('svBreakoutStatus');
  const boList = document.getElementById('svBreakoutList');
  const boCloseAllBtn = document.getElementById('svBreakoutCloseAllBtn');

  function formatSecs(s) {
    const m = Math.floor(s / 60);
    const sec = s % 60;
    return `${String(m).padStart(2, '0')}:${String(sec).padStart(2, '0')}`;
  }

  function updateBreakoutTimer(secs) {
    if (!boTimerBadge) return;
    boTimerBadge.textContent = `⏳ ${formatSecs(secs)} left`;
    if (secs <= 0 && cfg.parentRoomUrl) {
      window.location.href = cfg.parentRoomUrl;
    }
  }

  function renderActiveBreakouts(list) {
    if (!boList) return;
    if (!list.length) {
      boList.innerHTML = '<small style="color:var(--muted);">No active breakout rooms.</small>';
      return;
    }
    boList.innerHTML = list.map((b) => `
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;padding:8px 10px;border:1px solid var(--border);border-radius:10px;background:#fff;">
        <div>
          <strong style="font-size:12.5px;color:var(--primary);">${escapeHtml(b.title)}</strong>
          <div style="font-size:11px;color:var(--muted);">${b.count} inside · ⏳ ${formatSecs(b.remaining_secs)}</div>
        </div>
        <a href="${b.url}" class="btn btn-primary btn-sm" style="min-height:30px;padding:4px 10px;font-size:11px;">🎧 Join</a>
      </div>
    `).join('');
  }

  function getCsrfHeader() {
    const m = document.cookie.match(/csrftoken=([^;]+)/);
    return m ? { 'Content-Type': 'application/json', 'X-CSRFToken': m[1] } : { 'Content-Type': 'application/json' };
  }

  if (boForm) {
    boForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (boStatus) boStatus.innerHTML = '';
      const group_size = document.getElementById('boGroupSize').value;
      const duration_mins = document.getElementById('boDuration').value;
      const topic = document.getElementById('boTopic').value;
      const res = await fetch(cfg.breakoutStartUrl, {
        method: 'POST',
        headers: getCsrfHeader(),
        body: JSON.stringify({ group_size, duration_mins, topic })
      });
      const data = await res.json();
      if (data.ok) {
        if (boStatus) boStatus.innerHTML = `<div class="alert alert-success" style="font-size:12px;padding:8px 10px;">Created ${data.rooms.length} breakout room(s)! Students are moving now.</div>`;
      } else {
        if (boStatus) boStatus.innerHTML = `<div class="alert alert-error" style="font-size:12px;padding:8px 10px;">${data.error || 'Could not create breakout rooms.'}</div>`;
      }
    });
  }

  if (boCloseAllBtn) {
    boCloseAllBtn.addEventListener('click', async () => {
      await fetch(cfg.breakoutCloseUrl, { method: 'POST', headers: getCsrfHeader() });
      if (boStatus) boStatus.innerHTML = '<div class="alert alert-info" style="font-size:12px;padding:8px 10px;">All breakout rooms stopped.</div>';
    });
  }

  const topStopBoBtn = document.getElementById('svTopStopBreakoutBtn');
  if (topStopBoBtn) {
    topStopBoBtn.addEventListener('click', async () => {
      const res = await fetch(cfg.breakoutCloseUrl, { method: 'POST', headers: getCsrfHeader() });
      const data = await res.json();
      if (data.ok && data.parent_room_url) {
        window.location.href = data.parent_room_url;
      }
    });
  }

  window.addEventListener('beforeunload', () => {
    navigator.sendBeacon(cfg.leaveUrl, JSON.stringify({ peer_id: peerId }));
  });

  (async () => {
    await initMedia();
    await joinRoom();
    setInterval(syncLoop, 1000);
  })();
})();
