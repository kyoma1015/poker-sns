import { useEffect, useRef, useState } from 'react'
import { loadAuthorizedVideo, VIDEO_SERVER_ENABLED } from './videoApi'
import { supabase } from './supabase'
import { readLocalVideoPoster } from './videoPosterCache'
import { boundedVideoPoster, loadSharedVideoPoster, saveSharedVideoPoster, SHARED_VIDEO_POSTERS, VIDEO_POSTER_BACKFILL } from './videoSharedPoster'

/** Playback is gated until the server verifies JWT and post visibility per request. */
type PostVideoProps = { postId: string; videoPath?: string | null }

export default function PostVideo(props: PostVideoProps) {
  return <VideoPlayer key={JSON.stringify([props.postId, props.videoPath])} {...props} />
}

function VideoPlayer({ postId, videoPath }: PostVideoProps) {
  const [url, setUrl] = useState('')
  const [error, setError] = useState('')
  const [poster, setPoster] = useState('')
  const [owner, setOwner] = useState(false)
  const [sharedPoster, setSharedPoster] = useState(false)
  const [posterSave, setPosterSave] = useState('')
  const [playing, setPlaying] = useState(false)
  const [playbackError, setPlaybackError] = useState('')
  const [loading, setLoading] = useState(false)
  const requestPlayback = useRef<() => void>(() => {})
  const releasePlayback = useRef<() => void>(() => {})
  const player = useRef<HTMLVideoElement>(null)
  const posterGeneration = useRef(0)
  const posterProbeCleanup = useRef<(() => void) | null>(null)
  useEffect(() => {
    posterGeneration.current++
    posterProbeCleanup.current?.()
    posterProbeCleanup.current = null
    if (!VIDEO_SERVER_ENABLED) { setUrl(''); setError('動画再生は安全なサーバー接続の準備中です。'); return }
    let active = true
    let objectUrl = ''
    let posterRequest = 0
    const refreshPoster = async () => {
      const request = ++posterRequest
      if (!videoPath || document.hidden) return
      const image = await loadSharedVideoPoster(postId, videoPath).catch(() => '')
      if (active && request === posterRequest && !document.hidden) {
        setSharedPoster(Boolean(image))
        if (image) setPoster(image)
      }
    }
    let pending = false
    let generation = 0
    let viewerId: string | undefined
    let notifiedViewerId: string | undefined
    const clear = () => {
      generation++
      pending = false
      posterGeneration.current++
      posterProbeCleanup.current?.()
      const element = player.current
      if (element) {
        element.pause()
        element.removeAttribute('src')
        element.load()
      }
      if (objectUrl) URL.revokeObjectURL(objectUrl)
      objectUrl = ''
      setUrl('')
      setLoading(false)
      setPlaying(false)
      setPlaybackError('')
    }
    const invalidate = () => {
      active = false
      clear()
      setOwner(false)
      setSharedPoster(false)
      setPoster('')
      setError('動画を再生するには再読み込みしてください。')
    }
    const { data: { subscription } } = supabase.auth.onAuthStateChange((event, session) => {
      if ((event === 'SIGNED_IN' || event === 'TOKEN_REFRESHED') && session?.user.id) {
        notifiedViewerId = session.user.id
      }
      if (event === 'SIGNED_OUT' || event === 'USER_UPDATED' ||
        (viewerId !== undefined && notifiedViewerId !== undefined && notifiedViewerId !== viewerId)) {
        invalidate()
      }
    })
    setUrl('')
    setPoster('')
    setLoading(false)
    setPlaying(false)
    setPlaybackError('')
    setError('')
    const sessionReady = supabase.auth.getSession().then(({ data: { session }, error: sessionError }) => {
      if (!active) return false
      if (sessionError || !session?.user.id || (notifiedViewerId && notifiedViewerId !== session.user.id)) {
        setError('動画を読み込めません。権限を確認してください。')
        return false
      }
      viewerId = session.user.id
      // Only the already-visible feed card and its owner-scoped device poster are used here.
      setOwner(videoPath?.startsWith(viewerId + '/') ?? false)
      if (SHARED_VIDEO_POSTERS) void refreshPoster()
      else setPoster(readLocalVideoPoster(viewerId, videoPath || ''))
      return true
    }).catch(() => {
      if (active) setError('動画を読み込めません。権限を確認してください。')
      return false
    })
    releasePlayback.current = clear
    requestPlayback.current = () => {
      if (!active || pending || objectUrl) return
      const request = ++generation
      pending = true
      setLoading(true)
      setError('')
      void (async () => {
        if (!await sessionReady || !active || request !== generation) return
        const value = await loadAuthorizedVideo(postId)
        if (!active || request !== generation) { URL.revokeObjectURL(value); return }
        objectUrl = value
        setUrl(value)
      })().catch(() => {
        if (active && request === generation) setError('動画を読み込めません。権限を確認してください。')
      }).finally(() => {
        if (active && request === generation) { pending = false; setLoading(false) }
      })
    }
    const onVisibility = () => {
      if (document.hidden) {
        clear()
        if (SHARED_VIDEO_POSTERS) {
          posterRequest++
          setPoster('')
          setSharedPoster(false)
        }
      } else if (active && viewerId && SHARED_VIDEO_POSTERS) void refreshPoster()
    }
    document.addEventListener('visibilitychange', onVisibility)
    window.addEventListener('pagehide', clear)
    return () => {
      active = false
      clear()
      subscription.unsubscribe()
      document.removeEventListener('visibilitychange', onVisibility)
      window.removeEventListener('pagehide', clear)
    }
  }, [postId, videoPath])
  useEffect(() => {
    if (!url || poster) return
    const generation = ++posterGeneration.current
    const probe = document.createElement('video')
    probe.muted = true
    probe.defaultMuted = true
    probe.playsInline = true
    probe.preload = 'auto'
    let disposed = false
    let completed = false
    let frameCallback: number | null = null
    let frameVersion = 0
    let settleTimer: ReturnType<typeof setTimeout> | undefined
    let seekIndex = 0
    let timeout: ReturnType<typeof setTimeout> | undefined
    const seekTimes = [0.35, 0.8, 1.6, 2.8, 4.0]
    const isCurrent = () => !disposed && !completed && generation === posterGeneration.current
    const cleanup = () => {
      if (disposed) return
      disposed = true
      if (timeout !== undefined) clearTimeout(timeout)
      if (settleTimer !== undefined) clearTimeout(settleTimer)
      frameVersion++
      if (frameCallback !== null && typeof probe.cancelVideoFrameCallback === 'function') {
        probe.cancelVideoFrameCallback(frameCallback)
      }
      probe.removeEventListener('loadedmetadata', onMetadata)
      probe.removeEventListener('loadeddata', onFrame)
      probe.removeEventListener('seeked', onFrame)
      probe.removeEventListener('canplay', onFrame)
      probe.pause()
      probe.removeAttribute('src')
      try { probe.load() } catch { /* release even if decoder is gone */ }
    }
    const nextSeek = () => {
      if (!isCurrent() || !Number.isFinite(probe.duration) || probe.duration <= 0) return
      while (seekIndex < seekTimes.length) {
        const next = Math.min(seekTimes[seekIndex++], probe.duration * 0.85)
        if (next <= probe.currentTime + 0.05) continue
        try {
          frameVersion++
          if (frameCallback !== null && typeof probe.cancelVideoFrameCallback === 'function') probe.cancelVideoFrameCallback(frameCallback)
          frameCallback = null
          probe.currentTime = next
          return
        } catch { /* try next position */ }
      }
    }
    const capture = () => {
      if (!isCurrent() || probe.readyState < 2 || !probe.videoWidth || !probe.videoHeight) return false
      try {
        const canvas = document.createElement('canvas')
        const scale = Math.min(1, 640 / Math.max(probe.videoWidth, probe.videoHeight))
        canvas.width = Math.max(1, Math.round(probe.videoWidth * scale))
        canvas.height = Math.max(1, Math.round(probe.videoHeight * scale))
        const ctx = canvas.getContext('2d')
        if (!ctx) return false
        ctx.drawImage(probe, 0, 0, canvas.width, canvas.height)
        const side = Math.min(24, canvas.width, canvas.height)
        const pixels = ctx.getImageData(Math.floor((canvas.width - side) / 2), Math.floor((canvas.height - side) / 2), side, side).data
        if (!pixels.some((v, i) => i % 4 !== 3 && v > 16)) return false
        const dataUrl = boundedVideoPoster(canvas) || canvas.toDataURL('image/jpeg', 0.76)
        if (!isCurrent()) return false
        completed = true
        setPoster(dataUrl)
        cleanup()
        return true
      } catch { return false /* Safari decode/canvas failure must not block playback */ }
    }
    const onFrame = () => {
      if (!isCurrent()) return
      if (capture()) return
      const version = frameVersion
      if (frameCallback === null && typeof probe.requestVideoFrameCallback === 'function') {
        frameCallback = probe.requestVideoFrameCallback(() => {
          frameCallback = null
          if (version !== frameVersion || !isCurrent()) return
          if (capture()) return
          nextSeek()
        })
      }
      if (settleTimer !== undefined) clearTimeout(settleTimer)
      settleTimer = setTimeout(() => {
        settleTimer = undefined
        if (version !== frameVersion || !isCurrent()) return
        if (capture()) return
        nextSeek()
      }, 220)
    }
    const onMetadata = () => nextSeek()
    probe.addEventListener('loadedmetadata', onMetadata)
    probe.addEventListener('loadeddata', onFrame)
    probe.addEventListener('seeked', onFrame)
    probe.addEventListener('canplay', onFrame)
    timeout = setTimeout(cleanup, 7000)
    probe.src = url
    probe.load()
    posterProbeCleanup.current = cleanup
    return () => {
      cleanup()
      if (posterProbeCleanup.current === cleanup) posterProbeCleanup.current = null
    }
  }, [url, poster])
  useEffect(() => {
    if (!url || !player.current) return
    const element = player.current
    let active = true
    // Safari may require another direct gesture after the authorized fetch.
    void element.play().catch(() => {
      if (active) setPlaybackError('動画の操作ボタンから再生してください。')
    })
    return () => { active = false }
  }, [url])
  if (error) return <p role="status">{error}</p>

  return <div style={{ position: 'relative', margin: '10px 0 14px', borderRadius: 12, overflow: 'hidden', background: '#101010' }}>
    {!url && (poster
      ? <img src={poster} alt="動画のサムネイル" style={{ display: 'block', width: '100%', maxHeight: 480, objectFit: 'contain' }} />
      : <div aria-hidden="true" style={{ minHeight: 120 }} />)}
    {url && <video ref={player} key={postId} controls={playing || Boolean(playbackError)} playsInline preload="auto" src={url} poster={poster || undefined}
      onEnded={() => releasePlayback.current()}
      onPlay={() => { setPlaying(true); setPlaybackError('') }} onPause={() => setPlaying(false)}
      onError={() => setPlaybackError('動画を再生できません。形式または通信状態をご確認ください。')}
      style={{ display: 'block', width: '100%', maxHeight: 480, minHeight: 120, objectFit: 'contain' }} />}
    {!playing && !playbackError && <button type="button" aria-label="動画を再生" disabled={loading} onClick={event => {
      const video = event.currentTarget.parentElement?.querySelector('video')
      if (!video) { requestPlayback.current(); return }
      void video.play().catch(() => setPlaybackError('再生を開始できませんでした。動画の操作ボタンから再試行してください。'))
    }} style={{ position: 'absolute', inset: 0, border: 0, width: '100%', background: 'transparent', color: 'white', cursor: 'pointer', display: 'grid', placeItems: 'center' }}>
      <span aria-hidden="true" style={{ display: 'grid', placeItems: 'center', width: 60, height: 60, borderRadius: '50%', background: '#000a', fontSize: 28 }}>{loading ? '…' : '▶'}</span>
    </button>}
    {VIDEO_POSTER_BACKFILL && owner && poster && !sharedPoster && videoPath &&
      <div style={{ position: 'relative', zIndex: 1 }}>
        <button type="button" disabled={posterSave === '保存中…'} onClick={() => {
          setPosterSave('保存中…')
          void saveSharedVideoPoster(postId,videoPath,poster).then(() => {
            setSharedPoster(true)
            setPosterSave('サムネイルを保存しました。')
          }).catch(() => setPosterSave('サムネイルを保存できませんでした。'))
        }}>既存動画のサムネイルを補完</button>
        {posterSave && <span role="status">{posterSave}</span>}
      </div>}
    {playbackError && <p role="status" style={{ padding: '8px 12px', margin: 0, color: '#f5c8c8', fontSize: 12 }}>{playbackError}</p>}
  </div>
}
