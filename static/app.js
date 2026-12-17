(() => {
  const $ = (id) => document.getElementById(id);
  const audio = $("audioPlayer");
  const rows = $("songRows");

  let playlists = [];
  let songs = [];
  let librarySongs = [];
  let activePlaylistId = null;
  let view = "library";
  let currentSong = null;
  let queue = [];
  let shuffle = false;
  let repeat = "off";
  let toastTimer;
  let shuffleHistory = [];

  const esc = (value) =>
    String(value ?? "").replace(
      /[&<>"']/g,
      (c) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[c],
    );

  const time = (value) =>
    Number.isFinite(value)
      ? `${Math.floor(value / 60)}:${String(Math.floor(value % 60)).padStart(2, "0")}`
      : "0:00";

  function notify(message) {
    const el = $("toast");
    el.textContent = message;
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 2600);
  }

  async function api(url, options = {}) {
    const response = await fetch(url, options);
    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      throw new Error(data.error || "Something went wrong.");
    }

    return data;
  }

  const json = (method, body) => ({
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  async function loadPlaylists() {
    playlists = (await api("/api/playlists")).playlists;

    if (activePlaylistId && !playlists.some((p) => p.id === activePlaylistId)) {
      activePlaylistId = null;
    }

    if (!playlists.length) activePlaylistId = null;

    renderPlaylistNav();
  }

  function renderPlaylistNav() {
    $("playlistNavList").innerHTML = playlists
      .map(
        (p) => `
      <button class="nav-item playlist-nav ${
        view === "playlist" && p.id === activePlaylistId ? "active" : ""
      }" data-playlist="${p.id}">
        <span>♫</span>
        <span class="nav-playlist-name">${esc(p.name)}</span>
        <small>${p.song_count}</small>
      </button>
    `,
      )
      .join("");

    $("libraryNav").classList.toggle("active", view === "library");
    $("libraryCount").textContent = librarySongs.length;
  }

  async function loadLibrary() {
    librarySongs = (await api("/api/library")).songs;
    $("libraryCount").textContent = librarySongs.length;
  }

  async function loadSongs() {
    const url =
      view === "library"
        ? "/api/library"
        : activePlaylistId
          ? `/api/playlists/${activePlaylistId}/songs`
          : null;

    const data = url ? await api(url) : { songs: [] };

    songs = data.songs || [];
    queue = songs.slice();

    renderSongs();
  }

  function renderSongs() {
    const q = $("searchInput").value.trim().toLocaleLowerCase();

    const visible = songs.filter((s) =>
      `${s.title} ${s.artist}`.toLocaleLowerCase().includes(q),
    );

    $("songCount").textContent = songs.length;

    if (!visible.length) {
      const emptyTitle =
        view === "library"
          ? "Your library is empty."
          : "This playlist is empty.";

      const emptyText =
        view === "library"
          ? "Add your first song to start building your collection."
          : "Open Library and add songs to this playlist.";

      rows.innerHTML = `
        <tr>
          <td colspan="5" class="empty">
            <strong>${emptyTitle}</strong><br>${emptyText}
          </td>
        </tr>
      `;
      return;
    }

    rows.innerHTML = visible
      .map((s, i) => {
        const cover = s.cover_url
          ? `<img class="row-cover" src="${s.cover_url}" alt="">`
          : `<span class="row-cover fallback">♫</span>`;

        const editButton = `
        <button class="table-action edit-track"
          data-edit="${s.id}"
          title="Edit song"
          aria-label="Edit ${esc(s.title)}">✎</button>
      `;

        const action =
          view === "library"
            ? `<span class="row-add">
            ${
              playlists.length
                ? `<select aria-label="Choose playlist" data-target-playlist="${s.id}">
                  ${playlists
                    .map(
                      (p) => `
                    <option value="${p.id}">${esc(p.name)}</option>
                  `,
                    )
                    .join("")}
                </select>
                <button class="table-action add-track"
                  data-add="${s.id}" title="Add to playlist">＋</button>`
                : `<button class="small-action"
                  data-create-playlist-from-library="${s.id}"
                  title="Create a playlist first">＋ Playlist</button>`
            }
            ${editButton}
            <button class="table-action delete-track"
              data-delete-library="${s.id}"
              title="Delete from Library">×</button>
          </span>`
            : `<span class="row-add">
            ${editButton}
            <button class="table-action remove-track"
              data-remove="${s.id}"
              title="Remove from this playlist">−</button>
          </span>`;

        return `
        <tr class="${currentSong?.id === s.id ? "playing-row" : ""}">
          <td class="num">${String(i + 1).padStart(2, "0")}</td>
          <td>
            <button class="track-cell" data-play="${s.id}">
              ${cover}
              <span>
                <b>${esc(s.title)}</b>
                <small>${currentSong?.id === s.id ? "NOW PLAYING" : "PLAY TRACK"}</small>
              </span>
            </button>
          </td>
          <td>${esc(s.artist)}</td>
          <td>${esc((s.created_at || "").slice(0, 10))}</td>
          <td>${action}</td>
        </tr>
      `;
      })
      .join("");
  }

  function renderView() {
    const active = playlists.find((p) => p.id === activePlaylistId);

    $("pageTitle").innerHTML =
      view === "library"
        ? "Good music, <em>good mood.</em>"
        : esc(active?.name || "Playlist");

    $("collectionTitle").innerHTML = `
      ${view === "library" ? "Library" : esc(active?.name || "Playlist")}
      <span id="songCount">${songs.length}</span>
    `;

    $("sectionEyebrow").textContent =
      view === "library" ? "ALL YOUR MUSIC" : "YOUR PLAYLIST";

    $("libraryHint").textContent =
      view === "library"
        ? "Your Library stores every uploaded song. Add tracks to any playlist without duplicating the audio file."
        : "Removing a track here only removes it from this playlist. It stays safely in your Library.";

    $("renamePlaylistBtn").hidden = view !== "playlist";
    $("deletePlaylistBtn").hidden = view !== "playlist";
    $("hero").hidden = view !== "library";
    $("playlistCoverSection").hidden = view !== "playlist";

    $("heroMessage").textContent =
      "Your library keeps every song you upload. Build playlists from your collection.";

    $("heroAdd").textContent = "Add your first song ↗";
    $("heroAdd").hidden = librarySongs.length > 0;

    if (view === "playlist" && active) {
      $("playlistCoverName").textContent = active.name;
      $("playlistCoverCount").textContent =
        `${active.song_count} ${active.song_count === 1 ? "song" : "songs"}`;

      const art = $("playlistCoverArt");

      art.style.backgroundImage = active.cover_url
        ? `linear-gradient(90deg,rgba(20,22,19,.78),rgba(20,22,19,.12)),url("${active.cover_url}")`
        : "";

      art.classList.toggle("has-cover", !!active.cover_url);

      $("uploadPlaylistCoverBtn").textContent = active.cover_url
        ? "↻ Change cover photo"
        : "＋ Add cover photo";
    }

    $("playerContext").textContent =
      view === "library" ? "PLAYING FROM LIBRARY" : "PLAYING FROM PLAYLIST";

    renderPlaylistNav();
    renderSongs();
  }

  async function refresh() {
    await loadPlaylists();
    await loadLibrary();
    await loadSongs();
    renderView();
  }

  function setCurrentUI(song) {
    currentSong = song;

    $("nowTitle").textContent = song.title;
    $("nowArtist").textContent = song.artist;
    $("coverPlaceholder").hidden = !!song.cover_url;
    $("coverImage").hidden = !song.cover_url;

    if (song.cover_url) {
      $("coverImage").src = song.cover_url;
    }

    renderSongs();
  }

  async function playSong(song, autoplay = true) {
    if (!song) return;

    setCurrentUI(song);
    audio.src = song.audio_url;

    try {
      if (autoplay) await audio.play();
    } catch {
      notify("The audio file could not be played. Check its format.");
    }
  }

  async function playById(id) {
    const song =
      songs.find((s) => s.id === Number(id)) ||
      librarySongs.find((s) => s.id === Number(id));

    if (!song) return;

    queue = songs.slice();
    shuffleHistory = [];

    await playSong(song, true);
  }

  async function move(direction, fromEnded = false) {
    if (!queue.length) return;

    if (shuffle && queue.length > 1) {
      if (direction === "previous" && shuffleHistory.length) {
        const previousId = shuffleHistory.pop();
        const previousSong = queue.find((s) => s.id === previousId);

        if (previousSong) {
          await playSong(previousSong, true);
          return;
        }
      }

      const options = queue.filter((s) => s.id !== currentSong?.id);

      if (currentSong) shuffleHistory.push(currentSong.id);

      await playSong(options[Math.floor(Math.random() * options.length)], true);
      return;
    }

    let index = queue.findIndex((s) => s.id === currentSong?.id);

    if (index < 0) {
      index = direction === "next" ? -1 : 0;
    }

    let next = index + (direction === "next" ? 1 : -1);

    if (next < 0 || next >= queue.length) {
      if (repeat === "all") {
        next = (next + queue.length) % queue.length;
      } else if (fromEnded) {
        audio.pause();
        return;
      } else {
        next = (next + queue.length) % queue.length;
      }
    }

    await playSong(queue[next], true);
  }

  rows.addEventListener("click", async (e) => {
    const edit = e.target.closest("[data-edit]");

    if (edit) {
      openEditModal(edit.dataset.edit);
      return;
    }

    const play = e.target.closest("[data-play]");

    if (play) {
      await playById(play.dataset.play);
      return;
    }

    const createFromLibrary = e.target.closest(
      "[data-create-playlist-from-library]",
    );

    if (createFromLibrary) {
      openPlaylistModal("create");
      return;
    }

    const add = e.target.closest("[data-add]");

    if (add) {
      const select = rows.querySelector(
        `[data-target-playlist="${add.dataset.add}"]`,
      );

      try {
        await api(`/api/playlists/${select.value}/songs/${add.dataset.add}`, {
          method: "POST",
        });

        await refresh();
        notify("Added to playlist.");
      } catch (err) {
        notify(err.message);
      }

      return;
    }

    const remove = e.target.closest("[data-remove]");

    if (remove) {
      if (
        !confirm(
          "Remove this song from the playlist? It will remain in Library.",
        )
      ) {
        return;
      }

      try {
        await api(
          `/api/playlists/${activePlaylistId}/songs/${remove.dataset.remove}`,
          { method: "DELETE" },
        );

        await loadPlaylists();
        await loadSongs();
        renderView();

        notify("Removed from playlist.");
      } catch (err) {
        notify(err.message);
      }

      return;
    }

    const del = e.target.closest("[data-delete-library]");

    if (del) {
      if (
        !confirm(
          "Delete this song and its uploaded audio file from Library and every playlist?",
        )
      ) {
        return;
      }

      try {
        await api(`/api/songs/${del.dataset.deleteLibrary}`, {
          method: "DELETE",
        });

        if (currentSong?.id === Number(del.dataset.deleteLibrary)) {
          audio.pause();
          audio.removeAttribute("src");
          currentSong = null;

          $("nowTitle").textContent = "Nothing playing";
          $("nowArtist").textContent = "Choose a song from your library";
          $("coverImage").hidden = true;
          $("coverPlaceholder").hidden = false;
        }

        await refresh();
        notify("Song deleted from Library.");
      } catch (err) {
        notify(err.message);
      }
    }
  });

  $("playlistNavList").addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-playlist]");
    if (!btn) return;

    activePlaylistId = Number(btn.dataset.playlist);
    view = "playlist";
    $("searchInput").value = "";

    await loadSongs();
    renderView();
  });

  $("libraryNav").onclick = async () => {
    view = "library";
    $("searchInput").value = "";

    await loadSongs();
    renderView();
  };

  let playlistModalMode = "create";

  function openPlaylistModal(mode = "create") {
    playlistModalMode = mode;

    const playlist = playlists.find((p) => p.id === activePlaylistId);

    $("playlistModalTitle").innerHTML =
      mode === "rename"
        ? "Rename your <em>playlist.</em>"
        : "Create a <em>playlist.</em>";

    $("playlistModalDescription").textContent =
      mode === "rename"
        ? "Choose a new name for this playlist."
        : "Give this playlist a name to get started.";

    $("playlistNameInput").value =
      mode === "rename" ? playlist?.name || "" : "";

    $("savePlaylistBtn").innerHTML =
      mode === "rename"
        ? "Save changes <span>↗</span>"
        : "Create playlist <span>↗</span>";

    $("playlistFormError").textContent = "";
    $("playlistModalBackdrop").hidden = false;

    requestAnimationFrame(() => {
      $("playlistNameInput").focus();
      $("playlistNameInput").select();
    });
  }

  function closePlaylistModal() {
    $("playlistModalBackdrop").hidden = true;
    $("playlistForm").reset();
    $("playlistFormError").textContent = "";
  }

  $("createPlaylistBtn").onclick = () => openPlaylistModal("create");
  $("renamePlaylistBtn").onclick = () => openPlaylistModal("rename");
  $("closePlaylistModal").onclick = closePlaylistModal;
  $("cancelPlaylistModal").onclick = closePlaylistModal;

  $("playlistModalBackdrop").addEventListener("click", (e) => {
    if (e.target === $("playlistModalBackdrop")) {
      closePlaylistModal();
    }
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !$("playlistModalBackdrop").hidden) {
      closePlaylistModal();
    }
  });

  $("playlistForm").addEventListener("submit", async (e) => {
    e.preventDefault();

    const name = $("playlistNameInput").value.trim();

    if (!name) {
      $("playlistFormError").textContent = "Please enter a playlist name.";
      $("playlistNameInput").focus();
      return;
    }

    const button = $("savePlaylistBtn");
    button.disabled = true;

    try {
      if (playlistModalMode === "rename") {
        await api(
          `/api/playlists/${activePlaylistId}`,
          json("PATCH", { name }),
        );

        closePlaylistModal();
        await refresh();
        notify("Playlist renamed.");
      } else {
        const data = await api("/api/playlists", json("POST", { name }));

        activePlaylistId = data.playlist.id;
        view = "playlist";

        closePlaylistModal();
        await refresh();
        notify("Playlist created.");
      }
    } catch (err) {
      $("playlistFormError").textContent = err.message;
    } finally {
      button.disabled = false;
    }
  });

  $("uploadPlaylistCoverBtn").onclick = () => {
    $("playlistCoverInput").click();
  };

  $("playlistCoverInput").addEventListener("change", async (e) => {
    const file = e.target.files?.[0];

    if (!file || !activePlaylistId) return;

    const form = new FormData();
    form.append("cover", file);

    try {
      await api(`/api/playlists/${activePlaylistId}/cover`, {
        method: "POST",
        body: form,
      });

      await loadPlaylists();
      renderView();
      notify("Playlist cover updated.");
    } catch (err) {
      notify(err.message);
    } finally {
      e.target.value = "";
    }
  });

  $("deletePlaylistBtn").onclick = async () => {
    const p = playlists.find((x) => x.id === activePlaylistId);
    if (!p) return;

    if (
      !confirm(`Delete playlist "${p.name}"? Songs will remain in Library.`)
    ) {
      return;
    }

    try {
      await api(`/api/playlists/${activePlaylistId}`, {
        method: "DELETE",
      });

      activePlaylistId = null;
      view = "library";

      await refresh();
      notify("Playlist deleted.");
    } catch (err) {
      notify(err.message);
    }
  };

  function updateFileName(inputId, nameId, emptyText) {
    const input = $(inputId);
    const output = $(nameId);

    input.addEventListener("change", () => {
      output.textContent = input.files?.[0]?.name || emptyText;
      output.classList.toggle("has-file", Boolean(input.files?.length));
    });
  }

  updateFileName("audioFileInput", "audioFileName", "No file selected");
  updateFileName("coverFileInput", "coverFileName", "No image selected");

  let editingSongId = null;

  function resetSongModalLabels() {
    $("audioFileName").textContent = "No file selected";
    $("audioFileName").classList.remove("has-file");

    $("coverFileName").textContent = "No image selected";
    $("coverFileName").classList.remove("has-file");
  }

  function openModal() {
    editingSongId = null;

    $("songForm").reset();
    $("songForm").elements.audio.required = true;
    $("removeCoverField").hidden = true;

    $("modalTitle").innerHTML = "Add a new <em>track.</em>";
    $("songSubmitBtn").innerHTML = "Add to Library <span>↗</span>";

    $("audioFileName").textContent = "No file selected";
    $("coverFileName").textContent = "No image selected";
    $("formError").textContent = "";

    $("modalBackdrop").hidden = false;
  }

  function openEditModal(songId) {
    const song =
      librarySongs.find((item) => item.id === Number(songId)) ||
      songs.find((item) => item.id === Number(songId));

    if (!song) return;

    editingSongId = song.id;

    $("songForm").reset();
    $("songForm").elements.title.value = song.title;
    $("songForm").elements.artist.value = song.artist;
    $("songForm").elements.audio.required = false;

    $("removeCoverField").hidden = !song.cover_url;
    $("removeCoverInput").checked = false;

    $("modalTitle").innerHTML = "Edit your <em>track.</em>";
    $("songSubmitBtn").innerHTML = "Save changes <span>↗</span>";

    $("audioFileName").textContent = "Current audio will be kept";
    $("coverFileName").textContent = song.cover_url
      ? "Current cover will be kept"
      : "No cover image";

    $("formError").textContent = "";
    $("modalBackdrop").hidden = false;
  }

  function closeModal() {
    $("modalBackdrop").hidden = true;
    $("songForm").reset();
    $("formError").textContent = "";

    editingSongId = null;

    $("songForm").elements.audio.required = true;
    $("removeCoverField").hidden = true;

    $("modalTitle").innerHTML = "Add a new <em>track.</em>";
    $("songSubmitBtn").innerHTML = "Add to Library <span>↗</span>";

    resetSongModalLabels();
  }

  $("openModal").onclick = openModal;

  $("heroAdd").onclick = () =>
    view === "library"
      ? openModal()
      : ((view = "library"), loadSongs().then(renderView));

  $("closeModal").onclick = closeModal;

  $("modalBackdrop").addEventListener("click", (e) => {
    if (e.target === $("modalBackdrop")) {
      closeModal();
    }
  });

  $("songForm").addEventListener("submit", async (e) => {
    e.preventDefault();

    const button = e.currentTarget.querySelector("button[type=submit]");
    button.disabled = true;

    const formData = new FormData(e.currentTarget);

    try {
      if (editingSongId) {
        formData.delete("playlist_id");

        const editedId = editingSongId;

        await api(`/api/songs/${editedId}`, {
          method: "PATCH",
          body: formData,
        });

        const wasPlaying = currentSong?.id === editedId;
        const keepTime = audio.currentTime;
        const wasPaused = audio.paused;

        closeModal();
        await refresh();

        const updated = librarySongs.find((song) => song.id === editedId);

        if (wasPlaying && updated) {
          await playSong(updated, !wasPaused);

          if (Number.isFinite(audio.duration) && keepTime < audio.duration) {
            audio.currentTime = keepTime;
          }
        }

        notify("Song updated.");
      } else {
        $("uploadPlaylistId").value =
          view === "playlist" ? activePlaylistId : "";

        await api("/api/songs", {
          method: "POST",
          body: formData,
        });

        closeModal();
        view = "library";

        await refresh();
        notify("Song added to Library.");
      }
    } catch (err) {
      $("formError").textContent = err.message;
    } finally {
      button.disabled = false;
    }
  });

  $("searchInput").addEventListener("input", renderSongs);

  $("playBtn").onclick = async () => {
    if (!audio.src) {
      if (queue.length) {
        await playSong(queue[0], true);
      }
      return;
    }

    if (audio.paused) {
      audio.play().catch(() => notify("Playback could not start."));
    } else {
      audio.pause();
    }
  };

  $("nextBtn").onclick = () => move("next");
  $("prevBtn").onclick = () => move("previous");

  // SHUFFLE: uses the exact same active class as the Repeat button.
  $("shuffleBtn").onclick = () => {
    shuffle = !shuffle;

    const button = $("shuffleBtn");

    button.classList.toggle("repeat-active", shuffle);
    button.classList.toggle("shuffle-active", shuffle);

    button.title = shuffle ? "Shuffle on" : "Shuffle off";
    button.setAttribute("aria-label", button.title);
    button.setAttribute("aria-pressed", String(shuffle));

    notify(shuffle ? "Shuffle on" : "Shuffle off");
  };

  // REPEAT: Off → Repeat All → Repeat One → Off.
  $("repeatBtn").onclick = () => {
    repeat = repeat === "off" ? "all" : repeat === "all" ? "one" : "off";

    const button = $("repeatBtn");

    button.classList.toggle("repeat-active", repeat !== "off");
    button.dataset.repeat = repeat;
    button.textContent = repeat === "one" ? "↻¹" : "↻";

    button.title =
      repeat === "off"
        ? "Repeat off"
        : repeat === "one"
          ? "Repeat current track"
          : "Repeat playlist";

    button.setAttribute("aria-label", button.title);
    button.setAttribute("aria-pressed", String(repeat !== "off"));

    notify(
      repeat === "one"
        ? "Repeat current track"
        : repeat === "all"
          ? "Repeat playlist"
          : "Repeat off",
    );
  };

  $("volume").addEventListener("input", () => {
    audio.volume = Number($("volume").value);
  });

  audio.volume = 0.8;

  $("progress").addEventListener("input", () => {
    if (Number.isFinite(audio.duration)) {
      audio.currentTime = (Number($("progress").value) / 100) * audio.duration;
    }
  });

  audio.addEventListener("timeupdate", () => {
    $("currentTime").textContent = time(audio.currentTime);
    $("duration").textContent = time(audio.duration);

    $("progress").value = audio.duration
      ? (audio.currentTime / audio.duration) * 100
      : 0;
  });

  audio.addEventListener("ended", () => {
    if (repeat === "one" && currentSong) {
      audio.currentTime = 0;
      audio.play();
    } else {
      move("next", true);
    }
  });

  audio.addEventListener("play", () => {
    $("playBtn").textContent = "Ⅱ";
    $("playBtn").title = "Pause";
  });

  audio.addEventListener("pause", () => {
    $("playBtn").textContent = "▶";
    $("playBtn").title = "Play";
  });

  audio.addEventListener("error", () => {
    if (audio.src) {
      notify("This audio file could not be loaded.");
    }
  });

  refresh().catch((err) => notify(err.message));
})();
