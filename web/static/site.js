const $ = selector => document.querySelector(selector)
const menu = $('#menu')
function setMenu(open) {
  menu.setAttribute('aria-expanded', String(open))
  $('header').classList.toggle('open', open)
}
menu.onclick = () => {
  const opening = menu.getAttribute('aria-expanded') !== 'true'
  setMenu(opening)
  if (opening) $('#nav a').focus()
}
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && $('header.open')) {
    setMenu(false)
    menu.focus()
  }
})
document.addEventListener('click', e => {
  if (!e.target.closest('header')) setMenu(false)
})
document.addEventListener('focusin', e => {
  if (!e.target.closest('header')) setMenu(false)
})

for (const link of document.querySelectorAll('.language a')) {
  const syncHash = () => { link.hash = location.hash }
  syncHash()
  window.addEventListener('hashchange', syncHash)
}
for (const button of document.querySelectorAll('[data-filter]')) {
  button.onclick = () => {
    $('.filters [aria-pressed=true]').setAttribute('aria-pressed','false')
    button.setAttribute('aria-pressed','true')
    for (const card of document.querySelectorAll('.study')) {
      card.hidden = !!button.dataset.filter && card.dataset.method !== button.dataset.filter
    }
  }
}

const metric = $('#metric')
if (metric) {
  metric.onchange = () => document.querySelectorAll('.plot').forEach((plot,i) => {
    plot.hidden = i !== metric.selectedIndex
  })
  metric.onchange()
}

const videos = [...document.querySelectorAll('.stage video')]
if (videos.length) {
  const labels = document.querySelectorAll('.caption a')
  const thumbs = document.querySelectorAll('.reel button')
  const play = $('#play')
  const reduced = matchMedia('(prefers-reduced-motion: reduce)')
  let index = 0
  let visible = true
  let requested = !reduced.matches && !navigator.connection?.saveData
  function update() {
    const video = videos[index]
    if (requested && visible && !document.hidden) {
      if (!video.hasAttribute('src')) video.src = video.dataset.src
      video.play().catch(error => {
        if (error.name !== 'AbortError' && video === videos[index]) {
          requested = false
          state()
        }
      })
    } else video.pause()
  }
  function state() {
    const playing = !videos[index].paused
    play.classList.toggle('playing', playing)
    play.setAttribute('aria-label', playing ? play.dataset.pause : play.dataset.play)
  }
  function move(step) {
    videos[index].pause()
    videos[index].hidden = labels[index].hidden = true
    index = (index + step + videos.length) % videos.length
    thumbs.forEach((thumb,i) => thumb.setAttribute('aria-pressed',String(index === i)))
    const current = videos[index]
    if (current.currentTime > 0) current.currentTime = 0
    if (current.dataset.poster) current.poster = current.dataset.poster
    current.hidden = labels[index].hidden = false
    $('#count').textContent = String(index + 1).padStart(2, '0')
    $('.progress i').style.transform = 'scaleX(0)'
    update()
  }
  videos.forEach(video => {
    video.onplay = video.onpause = state
    video.onended = () => {
      if (video === videos[index] && requested) move(1)
    }
    video.ontimeupdate = () => {
      if (videos[index] === video && video.duration) {
        $('.progress i').style.transform = 'scaleX(' + video.currentTime/video.duration + ')'
      }
    }
  })
  thumbs.forEach((thumb,i) => {
    thumb.onclick = () => { if (i !== index) move(i-index) }
  })
  play.onclick = () => { requested = !requested; update() }
  $('#prev').onclick = () => move(-1)
  $('#next').onclick = () => move(1)
  reduced.onchange = () => { requested = !reduced.matches; update() }
  document.addEventListener('visibilitychange', update)
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting
    update()
  }).observe($('.stage'))
}

const copyEmail = $('#copy-email')
if (copyEmail) {
  const address = $('.email-options .address')
  const status = $('.email-options [role=status]')
  copyEmail.hidden = false
  copyEmail.onclick = async () => {
    try {
      await navigator.clipboard.writeText(address.textContent.trim())
      status.textContent = copyEmail.dataset.success
    } catch {
      window.getSelection()?.selectAllChildren(address)
      status.textContent = copyEmail.dataset.failure
    }
  }
}

// Chapter URLs work on first load, on selection and with browser history.
const chapters = document.querySelectorAll('.chapters a')
if (chapters?.length) {
  const film = $('#video')
  const jump = play => {
    const raw = new URLSearchParams(location.search).get('t')
    const second = /^\d+$/.test(raw) ? Number(raw) : 0
    film.currentTime = second < film.duration ? second : 0
    if (play) {
      film.scrollIntoView({block:'nearest'})
      film.play().catch(() => film.focus())
    }
  }
  const seek = play => {
    if (film.readyState) jump(play)
    else {
      film.onloadedmetadata = () => { film.onloadedmetadata = null; jump(play) }
      film.load()
    }
  }
  if (new URLSearchParams(location.search).has('t')) seek(false)
  let lastSearch = location.search
  window.addEventListener('popstate', () => {
    if (location.search !== lastSearch) seek(false)
    lastSearch = location.search
  })
  for (const chapter of chapters) chapter.onclick = event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
    event.preventDefault()
    if (location.href !== chapter.href) history.pushState(null, '', chapter.href)
    lastSearch = location.search
    seek(true)
  }
  film.addEventListener('timeupdate', () => {
    const active = [...chapters].filter(a => Number(a.dataset.second) <= film.currentTime).pop()
    for (const a of chapters) {
      if (a === active) a.setAttribute('aria-current','time')
      else a.removeAttribute('aria-current')
    }
  })
}
