const songList = document.getElementById("songList");
const audio = document.getElementById("audio");
let songs = [];
let currentId = null;
let isPlaying = false;
let shuffleEnabled = false;
let repeatEnabled = false;

const $ = (id) => document.getElementById(id);
function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
function formatTime(seconds) {
  if (!Number.isFinite(seconds)) return "0:00";
  const m = Math.floor(seconds / 60), s = Math.floor(seconds % 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}
async function refresh() {
  const response = await fetch("/api/songs");
  const data = await response.json();
  songs = data.songs;
  currentId = data.current_id;
  render();
}
function render() {
  $("songCount").textContent = songs.length;
  const query = $("searchInput").value.toLowerCase();
  const visible = songs.filter(s => `${s.title} ${s.artist}`.toLowerCase().includes(query));
  if (!visible.length) {
    songList.innerHTML = `<div class="empty-state"><div class="empty-note">♫</div><b>${songs.length ? "No matching songs." : "Your playlist is waiting."}</b><p>${songs.length ? "Try another search." : "Add an audio file to get started."}</p></div>`;
    return;
  }
  songList.innerHTML = visible.map((s) => `
    <div class="song-row ${s.id === currentId ? "selected" : ""}" data-id="${s.id}">
      <span class="row-number">${String(s.index + 1).padStart(2,"0")}</span>
      <button class="song-main" data-play="${s.id}"><span class="mini-cover" ${s.cover_url ? `style="background-image:url('${s.cover_url}')"` : ""}>${s.cover_url ? "" : "♫"}</span><span><b>${escapeHtml(s.title)}</b><small>${s.id === currentId ? "CURRENT TRACK" : "IN YOUR PLAYLIST"}</small></span></button>
      <span class="artist-name">${escapeHtml(s.artist)}</span>
      <button class="delete-btn" data-delete="${s.id}" title="Remove song">×</button>
    </div>`).join("");
}
async function playSong(id, autoplay = true) {
  const response = await fetch(`/api/songs/${id}/play`, {method:"POST"});
  if (!response.ok) return;
  currentId = id;
  const song = songs.find(s => s.id === id);
  if (!song) return;
  audio.src = `/uploads/${encodeURIComponent(song.filename)}`;
  $("nowTitle").textContent = song.title;
  $("nowArtist").textContent = song.artist;
  $("cover").classList.add("has-song");
  $("cover").innerHTML = song.cover_url
    ? `<img src="${song.cover_url}" alt="Album cover">`
    : `<span>♫</span>`;
  render();
  if (autoplay) {
    try { await audio.play(); isPlaying = true; $("playBtn").textContent = "Ⅱ"; }
    catch { isPlaying = false; $("playBtn").textContent = "▶"; }
  }
}
async function move(direction) {
  if (!songs.length) return;
  if (direction === "next" && shuffleEnabled && songs.length > 1) {
    const choices = songs.filter(song => song.id !== currentId);
    const picked = choices[Math.floor(Math.random() * choices.length)];
    await playSong(picked.id, true);
    return;
  }
  const response = await fetch(direction === "next" ? "/api/next" : "/api/previous", {method:"POST"});
  const data = await response.json();
  if (data.song) await playSong(data.song.id, true);
}
songList.addEventListener("click", async (event) => {
  const play = event.target.closest("[data-play]");
  const del = event.target.closest("[data-delete]");
  if (play) await playSong(play.dataset.play, true);
  if (del) {
    const response = await fetch(`/api/songs/${del.dataset.delete}`, {method:"DELETE"});
    if (response.ok) {
      if (currentId === del.dataset.delete) {
        audio.pause(); audio.removeAttribute("src"); isPlaying = false;
        $("playBtn").textContent = "▶"; $("nowTitle").textContent = "Nothing playing yet";
        $("nowArtist").textContent = "Choose a song from your playlist";
      }
      await refresh();
    }
  }
});
$("openModal").onclick = () => $("modal").classList.add("open");
$("closeModal").onclick = () => $("modal").classList.remove("open");
$("modal").addEventListener("click", e => { if (e.target === $("modal")) $("modal").classList.remove("open"); });
$("addForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.currentTarget;
  const message = $("formMessage");
  message.textContent = "Adding your song...";
  const response = await fetch("/api/songs", {method:"POST", body:new FormData(form)});
  const data = await response.json();
  if (!response.ok) { message.textContent = data.error || "Could not add song."; return; }
  form.reset(); message.textContent = "Added to your playlist!";
  await refresh();
  setTimeout(() => { $("modal").classList.remove("open"); message.textContent = ""; }, 700);
});
$("searchInput").addEventListener("input", render);
$("playBtn").onclick = async () => {
  if (!audio.src) {
    if (songs.length) await playSong(songs[0].id, true);
    return;
  }
  if (audio.paused) { await audio.play(); isPlaying = true; $("playBtn").textContent = "Ⅱ"; }
  else { audio.pause(); isPlaying = false; $("playBtn").textContent = "▶"; }
};
$("nextBtn").onclick = () => move("next");
$("prevBtn").onclick = () => move("previous");
$("shuffleBtn").onclick = () => {
  shuffleEnabled = !shuffleEnabled;
  $("shuffleBtn").classList.toggle("active-mode", shuffleEnabled);
};
$("repeatBtn").onclick = () => {
  repeatEnabled = !repeatEnabled;
  $("repeatBtn").classList.toggle("active-mode", repeatEnabled);
};
$("volume").addEventListener("input", () => { audio.volume = Number($("volume").value); });
audio.volume = 0.8;
audio.addEventListener("timeupdate", () => {
  $("currentTime").textContent = formatTime(audio.currentTime);
  $("duration").textContent = formatTime(audio.duration);
  $("progress").value = audio.duration ? audio.currentTime / audio.duration * 100 : 0;
});
$("progress").addEventListener("input", () => {
  if (audio.duration) audio.currentTime = audio.value / 100 * audio.duration;
});
audio.addEventListener("ended", () => {
  if (repeatEnabled && currentId) playSong(currentId, true);
  else move("next");
});
audio.addEventListener("play", () => { isPlaying = true; $("playBtn").textContent = "Ⅱ"; });
audio.addEventListener("pause", () => { isPlaying = false; $("playBtn").textContent = "▶"; });
refresh();
