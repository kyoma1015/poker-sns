// Actual React PostVideo in headless Chromium, backed by isolated Supabase
// through the real authorized media API. Never used in production builds.
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { mkdtempSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { createServer as createHttpServer } from 'node:http'
import { createServer as createViteServer } from 'vite'
import { chromium } from 'playwright-core'
import { verifyRecoveryRealExpiry } from './isolated_recovery_expiry_browser.mjs'
import { verifyRecoveryIdentityDeadlines } from './isolated_recovery_identity_deadlines.mjs'
import { verifyRecoveryConcurrentTabs } from './isolated_recovery_multitab.mjs'
import { verifyRecoveryBoundaries } from './isolated_recovery_boundaries.mjs'
import { verifyRecoveryTimeline } from './isolated_recovery_timeline.mjs'
import { verifyUploadReload } from './isolated_upload_reload.mjs'
import { verifyUploadInterruptions } from './isolated_upload_interruptions.mjs'
import { verifyComposerLifecycle } from './isolated_composer_lifecycle.mjs'
import { verifyAttachmentRequestRaces } from './isolated_attachment_races.mjs'
import { createVideoMediaHandler } from '../../api/video-media.ts'
import { createVideoFinalizeHandler } from '../../api/video-finalize.ts'
import { createIsolatedSupabaseVideoAdapters } from '../../api/video-isolated-supabase-adapters.ts'

export async function verifyRealBrowserPlayback({ postId, jwt, deniedJwt, anon, service, bytes, expectedContent = 'real isolated end-to-end', recoveryOnly=false, recoveryFixtures, attestedPublication }) {
  assert.ok(service && bytes?.length,'isolated full upload test credentials and media required')
  assert.ok(anon,'isolated anon key required')
  assert.equal(process.env.VITE_SUPABASE_URL, 'http://127.0.0.1:56321')
  const vite = await createViteServer({
    configFile: false,
    server: { middlewareMode: true, hmr: false },
    plugins: [{
      name: 'isolated-video-api-test-only',
      enforce: 'pre',
      transform(source, id) {
        const filename=id.split('?')[0]
        if (filename.endsWith('/src/supabase.ts')) {
          // Only the session source is injected. The real videoApi.ts
          // loadAuthorizedVideo implementation and PostVideo component run.
          return `import { createClient } from '@supabase/supabase-js'
          import { videoStorageFetch } from '/src/videoUploadTransport.ts'
          const jwt = window.__VIDEO_QA_JWT
          const viewerId = JSON.parse(atob(jwt.split('.')[1].replaceAll('-', '+').replaceAll('_', '/'))).sub
          const client = createClient('http://127.0.0.1:56321', window.__VIDEO_QA_ANON, {
            global: { headers: { Authorization: 'Bearer ' + jwt }, fetch: videoStorageFetch },
            auth: { persistSession:false, autoRefreshToken:false },
          })
          const authListeners = new Set()
          window.__VIDEO_QA_TRIGGER_SIGN_OUT = () => {
            for (const callback of authListeners) callback('SIGNED_OUT', null)
          }
          window.__VIDEO_QA_TRIGGER_AUTH = (event, id) => {
            for (const callback of authListeners) callback(event, {user:{id}})
          }
          // Isolated-only stubs for unrelated social tables absent from local QA schema.
          const empty = { data:[], error:null }
          const queryFor = table => {
            const query = new Proxy({}, { get(_target, key) {
              if (key === 'then') return (resolve, reject) => Promise.resolve().then(() =>
                window.__VIDEO_QA_SOCIAL?.[table]?.() || empty).then(resolve, reject)
              return () => query
            } })
            return query
          }
          export const supabase = {
            auth: {
              getSession: async () => window.__VIDEO_QA_GET_SESSION ? window.__VIDEO_QA_GET_SESSION() : ({ data:{session:{access_token:jwt,user:{id:viewerId}}}, error:null }),
              getUser: async () => {
                window.__VIDEO_QA_GET_USER_CALLS=(window.__VIDEO_QA_GET_USER_CALLS || 0)+1
                return window.__VIDEO_QA_GET_USER ? window.__VIDEO_QA_GET_USER(() => client.auth.getUser(jwt)) : client.auth.getUser(jwt)
              },
              onAuthStateChange: callback => {
                authListeners.add(callback)
                // Reproduce the SDK's initial same-session notification before
                // PostVideo's asynchronous getSession() has resolved.
                queueMicrotask(() => {
                  if (authListeners.has(callback)) callback('SIGNED_IN', {user:{id:window.__VIDEO_QA_INITIAL_AUTH_ID || viewerId}})
                })
                return { data: { subscription: { unsubscribe: () => authListeners.delete(callback) } } }
              },
            },
            from: table => table === 'posts' ? client.from('posts') : queryFor(table),
            rpc: async name => window.__VIDEO_QA_SOCIAL?.[name]?.() || empty,
            storage: client.storage,
          }`
        }
        if (recoveryOnly && filename.endsWith('/src/videoRecoveryCandidate.ts')) {
          assert.ok(source.includes('VIDEO_RECOVERY_CANDIDATE_ENABLED = false as boolean'))
          return source.replace('VIDEO_RECOVERY_CANDIDATE_ENABLED = false as boolean', "VIDEO_RECOVERY_CANDIDATE_ENABLED = (location.hostname === '127.0.0.1' && location.protocol === 'http:') as boolean")
        }
        if (filename.endsWith('/src/videoApi.ts')) {
          assert.ok(source.includes("VIDEO_SERVER_ENABLED = import.meta.env.VITE_VIDEO_SERVER_ENABLED === 'true'"),
            'production video feature gate unexpectedly changed')
          return source.replace("VIDEO_SERVER_ENABLED = import.meta.env.VITE_VIDEO_SERVER_ENABLED === 'true'",
            'VIDEO_SERVER_ENABLED = true as boolean')
        }
        return null

      },
    }],
  })
  const handler = createVideoMediaHandler({ isolatedLocalOnly: true })
  const adapters = createIsolatedSupabaseVideoAdapters('http://127.0.0.1:56321',anon,service,jwt)
  const finalize = createVideoFinalizeHandler(attestedPublication
    ? { ...adapters, publish: (...args) => args[5].startsWith('isolated timeline browser upload ')
      ? attestedPublication.publish(...args)
      : adapters.publish(...args) }
    : adapters,{isolatedLocalOnly:true,isolatedReplayInspection:true})
  let interruptedPublication
  let interruptedInspection = false
  const finalizeRequests = []
  const server = createHttpServer((req, res) => {
    if (req.url === '/internal/video/finalize') {
      void (async () => {
        const chunks=[]
        for await (const chunk of req) {
          chunks.push(chunk)
          if (Buffer.concat(chunks).length > 12288) {res.writeHead(413);res.end();return}
        }
        const raw=Buffer.concat(chunks)
        let body
        try {body=JSON.parse(raw.toString('utf8'))} catch {res.writeHead(400);res.end();return}
        const request = { action: body.action ?? 'publish', path: body.object_path }
        finalizeRequests.push(request)
        if (!interruptedInspection && interruptedPublication !== undefined &&
            request.path === interruptedPublication && request.action === 'recovery_inspect') {
          // Simulate temporary proof unavailability after the real TCP loss.
          // Manual retry still has to pass the genuine proof handler.
          interruptedInspection = true
          request.status = 503
          res.writeHead(503).end()
          return
        }
        const response={
          setHeader:(name,value)=>{res.setHeader(name,value);return response},
          status:code=>{res.statusCode=code;return response},
          json:value=>{
            request.status = res.statusCode
            if (interruptedPublication === undefined && res.statusCode === 201 &&
                request.action === 'publish' && body.content?.startsWith('isolated timeline browser upload ')) {
              assert.equal(res.headersSent, false, 'disconnect must precede response headers')
              interruptedPublication = request.path
              res.destroy()
              return response
            }
            res.setHeader('Content-Type','application/json');res.end(JSON.stringify(value));return response
          },
          end:()=>{res.end();return response},
        }
        await finalize({method:req.method,headers:{...req.headers,'content-length':String(raw.length)},body},response)
      })().catch(()=>{if(!res.headersSent)res.statusCode=503;if(!res.writableEnded)res.end()})
      return
    }
    const match = /^\/internal\/video\/media\/([0-9a-f-]{36})$/.exec(req.url || '')
    if (match) {
      const response = {
        setHeader: (name, value) => { res.setHeader(name, value); return response },
        status: code => { res.statusCode = code; return response },
        send: bytes => { res.end(bytes); return response },
        end: () => { res.end(); return response },
      }
      void handler({ method: req.method, headers: req.headers,
        query: { post_id: match[1] } }, response).catch(() => {
        if (!res.headersSent) res.statusCode = 503
        if (!res.writableEnded) res.end()
      })
      return
    }
    vite.middlewares(req, res)
  })
  let browser
  try {
    await new Promise(resolve => server.listen(0, '127.0.0.1', resolve))
    const address = server.address()
    assert.ok(address && typeof address !== 'string')
    browser = await chromium.launch({
      headless: true, args: ['--no-sandbox', '--autoplay-policy=no-user-gesture-required'] })
    const origin = 'http://127.0.0.1:' + address.port
    if (recoveryOnly) {await verifyRecoveryTimeline({browser,origin,jwt,anon,bytes,...recoveryFixtures});await verifyRecoveryBoundaries({browser,origin,jwt,anon,bytes,...recoveryFixtures});await verifyRecoveryConcurrentTabs({browser,origin,jwt,anon,bytes,...recoveryFixtures});await verifyRecoveryIdentityDeadlines({browser,origin,anon,bytes,...recoveryFixtures});await verifyRecoveryRealExpiry({browser,origin,anon,bytes,...recoveryFixtures});return}
    const page = await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true})
    const errors = []
    page.on('pageerror', error => errors.push(String(error)))
    page.on('console', message => { if (message.type() === 'error') errors.push(message.text()) })
    page.on('response', response => { if (response.url().includes('/internal/video/media/')) console.log('Chromium media HTTP status:',response.status()) })
    await page.addInitScript(({postId,jwt,anon}) => {
      window.__VIDEO_QA_POST_ID=postId
      window.__VIDEO_QA_JWT=jwt
      window.__VIDEO_QA_ANON=anon
    }, {postId,jwt,anon})
    const mediaRequests = []
    page.on('request', request => {
      if (request.url().includes('/internal/video/media/')) mediaRequests.push(request.url())
    })
    await page.goto(origin+'/tests/video/browser-post-video.html')
    const playButton = page.getByRole('button', { name: '動画を再生' })
    await playButton.waitFor()
    assert.equal(mediaRequests.length, 0)
    const mediaResponse = page.waitForResponse(response => response.url().includes('/internal/video/media/'))
    await playButton.evaluate(button => { button.click(); button.click() })
    const response = await mediaResponse
    assert.equal(response.status(), 200)
    assert.equal(mediaRequests.length, 1, 'rapid double activation shares one request')
    const video = page.locator('[data-testid="timeline-post"][data-post-id="'+postId+'"] video')
    try { await video.waitFor({timeout:20000}) } catch(error) {
      throw new Error('Browser feed did not render owner video: '+JSON.stringify({html:(await page.locator('main').allTextContents()).slice(0,3),errors}),{cause:error})
    }
    try {
      await page.waitForFunction(() => {
        const el=document.querySelector('video')
        return el && el.readyState>=2 && el.videoWidth>0 && el.duration>0
      },null,{timeout:20000})
    } catch (error) {
      const diagnostic = await video.evaluate(el => ({readyState:el.readyState, networkState:el.networkState,
        mediaError:el.error?.code, canPlayWebm:el.canPlayType('video/webm; codecs="vp8"'),
        currentSrc:el.currentSrc.slice(0,80)})).catch(e=>({evaluationError:String(e)}))
      throw new Error('Chromium media readiness failed: '+JSON.stringify({diagnostic,errors}),{cause:error})
    }
    const receivedBytes = await video.evaluate(async el => {
      if (!el.currentSrc.startsWith('blob:')) throw new Error('expected local playback Blob')
      return (await (await fetch(el.currentSrc)).blob()).size
    })
    assert.equal(receivedBytes, bytes.length)
    assert.equal(mediaRequests.length, 1)
    console.log('PASS: click-only transfer, one authorized request, body bytes:', receivedBytes)
    await video.evaluate(el=>el.play())
    await page.waitForFunction(() => document.querySelector('video')?.currentTime>0,
      null,{timeout:15000})
    assert.equal(await page.evaluate(() => document.documentElement.clientWidth),390, 'mobile layout viewport must match device width')
    const videoBox = await video.boundingBox()
    assert.ok(videoBox && videoBox.width <= 390, 'mobile video must fit a 390px viewport')
    assert.equal(await page.getByText('動画を再生するには再読み込みしてください。').count(),0,
      'initial same-session SIGNED_IN must not invalidate playback')
    const playbackUrl = await video.getAttribute('src')
    const ownerId = JSON.parse(Buffer.from(jwt.split('.')[1], 'base64url').toString()).sub
    const otherId = JSON.parse(Buffer.from(deniedJwt.split('.')[1], 'base64url').toString()).sub
    await page.evaluate(ownerId => window.__VIDEO_QA_TRIGGER_AUTH('TOKEN_REFRESHED', ownerId), ownerId)
    assert.equal(await video.getAttribute('src'), playbackUrl, 'same-user refresh preserves playback')
    await page.evaluate(ownerId => window.__VIDEO_QA_TRIGGER_AUTH('SIGNED_IN', ownerId), ownerId)
    assert.equal(await video.getAttribute('src'), playbackUrl, 'same-user SIGNED_IN preserves playback')
    await page.evaluate(() => {
      window.__VIDEO_QA_REVOKED_URLS = []
      const revoke = URL.revokeObjectURL.bind(URL)
      URL.revokeObjectURL = value => { window.__VIDEO_QA_REVOKED_URLS.push(value); revoke(value) }
    })
    await page.evaluate(otherId => window.__VIDEO_QA_TRIGGER_AUTH('SIGNED_IN', otherId), otherId)
    await page.waitForFunction(() => !document.querySelector('video'))
    assert.ok((await page.evaluate(() => window.__VIDEO_QA_REVOKED_URLS)).includes(playbackUrl),
      'direct account switch revokes the exact Blob URL')
    console.log('PASS: mobile 390px playback; same-user refresh preserved; direct SIGNED_IN switch revoked prior Blob')
    await page.close()

    // A foreign SIGNED_IN notification racing with getSession must not let
    // an old-session media request begin or render an old-account Blob.
    const earlySwitch = await browser.newPage()
    await earlySwitch.addInitScript(({postId,jwt,anon,otherId}) => {
      window.__VIDEO_QA_POST_ID=postId
      window.__VIDEO_QA_JWT=jwt
      window.__VIDEO_QA_ANON=anon
      window.__VIDEO_QA_INITIAL_AUTH_ID=otherId
    },{postId,jwt,anon,otherId})
    let staleMediaRequests=0
    earlySwitch.on('request',request => {
      if(request.url().includes('/internal/video/media/')) staleMediaRequests++
    })
    await earlySwitch.goto(origin+'/tests/video/browser-post-video.html')
    await earlySwitch.getByText('動画を読み込めません。権限を確認してください。').waitFor({timeout:20000})
    assert.equal(staleMediaRequests,0,'early foreign SIGNED_IN must prevent stale-session media fetch')
    assert.equal(await earlySwitch.locator('video').count(),0,'early account switch must not render old video')
    await earlySwitch.close()
    console.log('PASS: early foreign SIGNED_IN prevents stale-session media request and playback')
    // Pause a real authorized media request, switch identities, then release it.
    // Its late response must be revoked without rendering a video element.
    const pending = await browser.newPage()
    let release
    const gate = new Promise(resolve => { release = resolve })
    let requestStarted
    const started = new Promise(resolve => { requestStarted = resolve })
    await pending.route('**/internal/video/media/*', async route => {
      requestStarted()
      await gate
      await route.continue()
    })
    await pending.addInitScript(({postId,jwt,anon}) => {
      window.__VIDEO_QA_POST_ID=postId
      window.__VIDEO_QA_JWT=jwt
      window.__VIDEO_QA_ANON=anon
      window.__VIDEO_QA_REVOKED_URLS=[]
      const revoke=URL.revokeObjectURL.bind(URL)
      URL.revokeObjectURL=value=>{window.__VIDEO_QA_REVOKED_URLS.push(value);revoke(value)}
    },{postId,jwt,anon})
    await pending.goto(origin+'/tests/video/browser-post-video.html')
    await pending.getByRole('button',{name:'動画を再生'}).click()
    let requestTimeout
    try {
      await Promise.race([started, new Promise((_, reject) => { requestTimeout = setTimeout(() => reject(new Error('media request did not start')), 20000) })])
    } finally { clearTimeout(requestTimeout) }
    await pending.evaluate(otherId => window.__VIDEO_QA_TRIGGER_AUTH('SIGNED_IN', otherId),otherId)
    release()
    await pending.waitForFunction(() => window.__VIDEO_QA_REVOKED_URLS.length > 0)
    assert.equal(await pending.locator('video').count(),0,'late media cannot render for switched account')
    await pending.close()
    console.log('PASS: in-flight media response revoked after direct account switch')
    // Mount the ACTUAL Timeline.tsx and read the real local PostgREST posts.
    // Only unrelated social tables and RPCs are stubbed (no local QA schema).
    const timelinePage=await browser.newPage()
    await timelinePage.addInitScript(({jwt,anon}) => {
      window.__VIDEO_QA_JWT=jwt
      window.__VIDEO_QA_ANON=anon
    },{jwt,anon})
    await timelinePage.goto(origin+'/tests/video/browser-real-timeline.html')
    const timelineErrors=[]
    timelinePage.on('pageerror',error=>timelineErrors.push(String(error)))
    timelinePage.on('console',message=>{if(message.type()==='error')timelineErrors.push(message.text())})
    try {
      await timelinePage.getByRole('button',{name:'おすすめ'}).click({timeout:20000})
      await timelinePage.getByText(expectedContent,{exact:true}).waitFor({timeout:20000})
    } catch(error) {
      throw new Error('Actual Timeline mount/feed failed: '+JSON.stringify({
        body:(await timelinePage.locator('body').allTextContents()).slice(0,2).map(t=>t.slice(0,900)),
        errors:timelineErrors
      }),{cause:error})
    }
    const watchedTimelineMedia = []
    timelinePage.on('request', request => {
      if (request.url().includes('/internal/video/media/')) watchedTimelineMedia.push(request.url())
    })
    await timelinePage.reload()
    await timelinePage.getByRole('button',{name:'おすすめ'}).click({timeout:20000})
    const videoArticle = timelinePage.locator('article').filter({hasText:expectedContent})
    await videoArticle.getByRole('button',{name:'動画を再生'}).waitFor({timeout:20000})
    await timelinePage.mouse.wheel(0, 600)
    await timelinePage.waitForLoadState('networkidle')
    assert.equal(watchedTimelineMedia.length,0,'reload and scroll must transfer zero video bytes')
    assert.equal(await timelinePage.locator('article video').count(),0)
    console.log('PASS: Timeline reload and scroll, media requests=0, video bytes=0')
    await videoArticle.getByRole('button',{name:'動画を再生'}).click()
    const actualVideo=timelinePage.locator('article video').first()
    await actualVideo.waitFor({timeout:20000})
    await timelinePage.waitForFunction(() => {
      const el=document.querySelector('article video')
      return el && el.readyState>=2 && el.videoWidth>0
    },null,{timeout:20000})
    await actualVideo.evaluate(el=>el.play())
    await timelinePage.waitForFunction(() => document.querySelector('article video')?.currentTime>0,
      null,{timeout:15000})
    // Real Chromium account-switch regression: an untrusted session draft
    // owned by another user must not be displayed in the composer.
    const foreignDraft='FOREIGN-ACCOUNT-PRIVATE-DRAFT-'+Date.now()
    await timelinePage.evaluate(({foreignOwner,foreignDraft}) => {
      sessionStorage.setItem('poker-id-pending-video-v1',JSON.stringify({
        owner:foreignOwner,
        path:foreignOwner+'/22222222-2222-4222-8222-222222222222.webm',
        content:foreignDraft,
      }))
    },{foreignOwner:'33333333-3333-4333-8333-333333333333',foreignDraft})
    await timelinePage.reload()
    await timelinePage.getByRole('button',{name:'おすすめ'}).click({timeout:20000})
    await timelinePage.getByText(expectedContent,{exact:true}).waitFor({timeout:20000})
    // Wait for the asynchronous authenticated restore to finish rather than
    // using a fixed delay that can pass before getUser resolves on slow CI.
    await timelinePage.waitForFunction(() =>
      sessionStorage.getItem('poker-id-pending-video-v1') === null,
      null,{timeout:20000})
    assert.equal(await timelinePage.getByText(foreignDraft,{exact:true}).count(),0,
      'foreign account session draft must not render in actual Timeline')
    assert.equal(await timelinePage.getByRole('dialog',{name:'新しい投稿'}).count(),0,
      'foreign account session draft must not open composer')
    assert.equal(await timelinePage.evaluate(() => sessionStorage.getItem('poker-id-pending-video-v1')),null,
      'foreign pending draft pointer must be removed without deleting the Storage object')
    console.log('PASS: REAL Chromium account switch rejects foreign pending video draft and clears local pointer')
    // Same-owner recovery must preserve the draft and open the composer.
    const ownedDraft='OWN-ACCOUNT-PENDING-VIDEO-'+Date.now()
    await timelinePage.evaluate(({owner,ownedDraft}) => {
      sessionStorage.setItem('poker-id-pending-video-v1',JSON.stringify({
        owner,
        path:owner+'/22222222-2222-4222-8222-222222222222.webm',
        content:ownedDraft,
      }))
    },{owner:JSON.parse(Buffer.from(jwt.split('.')[1],'base64url').toString('utf8')).sub,ownedDraft})
    await timelinePage.reload()
    const restoredComposer=timelinePage.getByRole('dialog',{name:'新しい投稿'})
    await restoredComposer.waitFor({timeout:20000})
    assert.equal(await restoredComposer.getByPlaceholder('ポーカーについて何を投稿する？').inputValue(),ownedDraft,
      'same-owner pending draft must be restored after reload')
    await restoredComposer.getByRole('status').filter({hasText:'動画はアップロード済みです。'}).waitFor()
    assert.equal(await restoredComposer.getByRole('button',{name:'添付を解除'}).isDisabled(),true,
      'restored pending media must not be silently detached')
    await restoredComposer.getByPlaceholder('ポーカーについて何を投稿する？').fill('edited recovered draft')
    await restoredComposer.getByRole('button',{name:'投稿内容を元に戻す'}).click()
    assert.equal(await restoredComposer.getByPlaceholder('ポーカーについて何を投稿する？').inputValue(),ownedDraft)
    await timelinePage.evaluate(() => sessionStorage.removeItem('poker-id-pending-video-v1'))
    await timelinePage.reload()
    console.log('PASS: REAL Chromium restores same-owner pending draft after reload')
    // Changed route: actual Timeline converts MOV before any reservation/upload.
    const movPage=await browser.newPage()
    await movPage.addInitScript(({jwt,anon})=>{window.__VIDEO_QA_JWT=jwt;window.__VIDEO_QA_ANON=anon},{jwt,anon})
    let prematureMovWrites=0
    movPage.on('request',request=>{if(request.method()==='POST'&&/video_reserve|storage\/v1\/object\/post-videos/.test(request.url()))prematureMovWrites++})
    await movPage.goto(origin+'/tests/video/browser-real-timeline.html')
    await movPage.evaluate(()=>window.dispatchEvent(new Event('poker-id-open-compose')))
    const movComposer=movPage.getByRole('dialog',{name:'新しい投稿'})
    await movComposer.waitFor()
    const movPicker=movPage.locator('input[type="file"][accept*="video/mp4"]')
    // The generic Storage fixture can be silent. The MOV path now fails
    // closed without decoded PCM, so exercise conversion with audible input.
    const movDir = mkdtempSync(join(tmpdir(),'poker-audible-mov-'))
    let audibleMov
    try {
      const movPath = join(movDir,'fixture.mov')
      execFileSync('ffmpeg',[
        '-v','error','-f','lavfi','-i','testsrc2=size=160x120:rate=15',
        '-f','lavfi','-i','sine=frequency=880:sample_rate=44100',
        '-t','2','-c:v','libx264','-pix_fmt','yuv420p','-preset','ultrafast','-c:a','aac',
        '-movflags','+faststart','-y',movPath,
      ])
      audibleMov = readFileSync(movPath)
    } finally { rmSync(movDir,{recursive:true,force:true}) }
    await movPicker.setInputFiles({name:'phone.mov',mimeType:'video/quicktime',buffer:audibleMov})
    // The compatible fixture must reach preview with no conversion clicks.
    try {
      await movComposer.locator('video').waitFor({timeout:25000})
    } catch (error) {
      // Capture the actual conversion failure instead of masking it as a
      // generic missing-preview timeout. Do not upload or mutate any media.
      const diagnostic = await movComposer.evaluate(dialog => ({
        text: dialog.innerText.slice(0,2500),
        videoCount: dialog.querySelectorAll('video').length,
      }))
      throw new Error('MOV conversion did not produce a preview: '+JSON.stringify(diagnostic),{cause:error})
    }
    assert.equal(await movComposer.getByRole('button',{name:/MOV変換を開始|変換後の音声を確認/}).count(),0)
    const localMp4=await movComposer.locator('video').evaluate(async video=>{
      const blob=await (await fetch(video.src)).blob();return {type:blob.type,size:blob.size}
    })
    assert.equal(localMp4.type,'video/mp4');assert.ok(localMp4.size>0&&localMp4.size<=20*1024*1024)
    assert.equal(prematureMovWrites,0,'conversion selection must not reserve or upload')
    await movComposer.getByRole('button',{name:'添付を解除'}).click()
    await movPage.evaluate(()=>{
      OfflineAudioContext.prototype.decodeAudioData = async () => { throw new DOMException('unsupported', 'EncodingError') }
      window.__MOV_CLOSED=0;const close=AudioContext.prototype.close
      AudioContext.prototype.close=function(...args){window.__MOV_CLOSED++;return close.apply(this,args)}
    })
    await movPicker.setInputFiles({name:'cancel.mov',mimeType:'video/quicktime',buffer:audibleMov})
    await movComposer.getByRole('button',{name:'MOV変換を開始',exact:true}).waitFor()
    await movComposer.getByRole('button',{name:'×',exact:true}).click()
    await movPage.waitForFunction(()=>window.__MOV_CLOSED>0)
    await movPage.evaluate(()=>window.dispatchEvent(new Event('poker-id-open-compose')))
    await movComposer.waitFor()
    assert.equal(await movComposer.locator('video').count(),0,'closed conversion must not resurrect attachment')
    assert.equal(prematureMovWrites,0)
    await movPage.close()
    console.log('PASS: actual Timeline MOV -> bounded MP4 preview; close cancels audio/attachment without reservation or upload')
    // Resolve two metadata checks in reverse order. The first selection must
    // never overwrite the latest accepted file in the actual Timeline UI.
    const selectionPage=await browser.newPage()
    await selectionPage.addInitScript(({jwt,anon})=>{
      window.__VIDEO_QA_JWT=jwt
      window.__VIDEO_QA_ANON=anon
    },{jwt,anon})
    await selectionPage.goto(origin+'/tests/video/browser-real-timeline.html')
    await selectionPage.evaluate(()=>window.dispatchEvent(new Event('poker-id-open-compose')))
    const selectionComposer=selectionPage.getByRole('dialog',{name:'新しい投稿'})
    await selectionComposer.waitFor()
    await selectionPage.locator('article').getByRole('button',{name:'動画を再生'}).first().waitFor({timeout:20000})
    await selectionPage.waitForFunction(()=>![...document.querySelectorAll('article')].some(a=>a.textContent?.includes('動画を読み込み中')) )
    await selectionPage.evaluate(()=>{
      const create=document.createElement.bind(document)
      const createUrl=URL.createObjectURL.bind(URL)
      window.__VIDEO_SELECTION_CHECKS=[]
      window.__VIDEO_SELECTION_URLS={}
      document.createElement=(tag,...args)=>{
        if(tag!=='video') return create(tag,...args)
        const fake={duration:2,preload:'',src:'',onloadedmetadata:null,onerror:null,removeAttribute(){},load(){}}
        window.__VIDEO_SELECTION_CHECKS.push(fake)
        return fake
      }
      URL.createObjectURL=value=>{
        const url=createUrl(value)
        if(value instanceof File) window.__VIDEO_SELECTION_URLS[value.name]=url
        return url
      }
      window.__VIDEO_SELECTION_RESTORE=()=>{document.createElement=create}
    })
    const picker=selectionPage.locator('input[type="file"][accept*="video/mp4"]')
    await picker.setInputFiles({name:'older.webm',mimeType:'video/webm',buffer:bytes})
    await picker.setInputFiles({name:'latest.webm',mimeType:'video/webm',buffer:bytes})
    await selectionPage.waitForFunction(()=>window.__VIDEO_SELECTION_CHECKS.length===2)
    await selectionPage.evaluate(()=>{
      window.__VIDEO_SELECTION_RESTORE()
      window.__VIDEO_SELECTION_CHECKS[1].onloadedmetadata()
    })
    const selectedPreview=selectionComposer.locator('video')
    await selectedPreview.waitFor()
    const latestUrl=await selectedPreview.getAttribute('src')
    assert.equal(latestUrl,await selectionPage.evaluate(()=>window.__VIDEO_SELECTION_URLS['latest.webm']))
    await selectionPage.evaluate(()=>window.__VIDEO_SELECTION_CHECKS[0].onloadedmetadata())
    // Flush React's next rendering turn after the older Promise settles.
    await selectionPage.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))))
    assert.equal(await selectedPreview.getAttribute('src'),latestUrl,'older metadata completion cannot replace latest preview')
    console.log('PASS: actual Timeline reverse metadata completion preserves latest video selection')
    await selectionComposer.getByRole('button',{name:'添付を解除'}).click()
    const holdCrossAttachmentMetadata=async name=>{
      await selectionPage.evaluate(()=>{
        const create=document.createElement.bind(document)
        document.createElement=(tag,...args)=>{
          if(tag!=='video') return create(tag,...args)
          document.createElement=create
          const fake={duration:2,preload:'',src:'',onloadedmetadata:null,onerror:null,removeAttribute(){},load(){}}
          window.__VIDEO_CROSS_ATTACHMENT=fake
          return fake
        }
      })
      await picker.setInputFiles({name,mimeType:'video/webm',buffer:bytes})
      await selectionPage.waitForFunction(()=>Boolean(window.__VIDEO_CROSS_ATTACHMENT?.onloadedmetadata))
    }
    const releaseCrossAttachmentMetadata=async()=>{
      await selectionPage.evaluate(()=>window.__VIDEO_CROSS_ATTACHMENT.onloadedmetadata())
      await selectionPage.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))))
    }
    await holdCrossAttachmentMetadata('before-image.webm')
    await selectionPage.locator('input[accept="image/jpeg,image/png,image/webp"]').setInputFiles({
      name:'selected.png',mimeType:'image/png',
      buffer:Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a9foAAAAASUVORK5CYII=','base64'),
    })
    await selectionComposer.getByAltText('添付画像1').waitFor()
    await releaseCrossAttachmentMetadata()
    assert.equal(await selectionComposer.locator('video').count(),0,'image selection cancels older pending video validation')
    assert.equal(await selectionComposer.getByAltText('添付画像1').count(),1,'selected image stays attached')
    await selectionComposer.getByRole('button',{name:'添付を解除'}).click()
    await holdCrossAttachmentMetadata('before-poll.webm')
    await selectionComposer.getByRole('button',{name:'📊 アンケート',exact:true}).click()
    await releaseCrossAttachmentMetadata()
    assert.equal(await selectionComposer.getByRole('button',{name:'📊 アンケート',exact:true}).getAttribute('aria-pressed'),'true')
    assert.equal(await selectionComposer.locator('video').count(),0,'poll mode cancels older pending video validation')
    console.log('PASS: actual Timeline image and poll selection cancel stale pending video metadata')
    await selectionPage.close()
    await verifyUploadReload({browser,origin,jwt,anon,bytes})
    await verifyUploadInterruptions({browser,origin,jwt,anon,bytes})
    await verifyComposerLifecycle({browser,origin,jwt,anon,bytes})
    await verifyAttachmentRequestRaces({browser,origin,jwt,anon,bytes})
    // Verify the real browser duration reader cannot hang on a corrupt video.
    // Advance Chromium's virtual clock by 15 seconds without a real 15s delay.
    const timeoutPage=await browser.newPage()
    await timeoutPage.addInitScript(({jwt,anon}) => {
      window.__VIDEO_QA_JWT=jwt
      window.__VIDEO_QA_ANON=anon
    },{jwt,anon})
    await timeoutPage.clock.install()
    await timeoutPage.goto(origin+'/tests/video/browser-real-timeline.html')
    await timeoutPage.evaluate(async () => {
      const module=await import('/src/videoUpload.ts')
      // A deliberately non-signalling element proves the timer, not the
      // browser's normal immediate corrupt-file error path.
      const originalCreate=document.createElement.bind(document)
      const originalUrl=URL.createObjectURL
      const originalRevoke=URL.revokeObjectURL
      document.createElement=(tag,...args)=>tag==='video'
        ? {preload:'',onloadedmetadata:null,onerror:null,src:'',removeAttribute(){},load(){}}
        : originalCreate(tag,...args)
      URL.createObjectURL=()=> 'blob:isolated-timeout'
      URL.revokeObjectURL=()=> { window.__VIDEO_TIMEOUT_REVOKED=true }
      const corrupt=new File([new Uint8Array([0,1,2,3])],'corrupt.webm',{type:'video/webm'})
      window.__VIDEO_TIMEOUT_RESULT='pending'
      void module.readVideoDuration(corrupt).then(
        ()=> { window.__VIDEO_TIMEOUT_RESULT='unexpected_success' },
        ()=> { window.__VIDEO_TIMEOUT_RESULT='rejected' })
    })
    await timeoutPage.clock.fastForward(15000)
    await timeoutPage.waitForFunction(() => window.__VIDEO_TIMEOUT_RESULT !== 'pending',null,{timeout:1000})
    assert.equal(await timeoutPage.evaluate(() => window.__VIDEO_TIMEOUT_RESULT),'rejected',
      'corrupt Chromium metadata must reject by 15-second deadline')
    await timeoutPage.close()
    console.log('PASS: Chromium video metadata rejects within virtual 15-second timeout')
    // Full real Timeline UI flow: file picker -> local Storage -> HTTP finalize
    // -> RLS PostgREST feed refresh -> real PostVideo Chromium playback.
    const uploadText='isolated timeline browser upload '+Date.now()
    await timelinePage.evaluate(() => window.dispatchEvent(new Event('poker-id-open-compose')))
    const composer=timelinePage.getByRole('dialog',{name:'新しい投稿'})
    await composer.waitFor({timeout:15000})
    await composer.getByPlaceholder('ポーカーについて何を投稿する？').fill(uploadText)
    // Reservation RPC must exist in the disposable HTTP stack before the
    // real client can upload. Never mock a successful reservation response.
    const reservationPreflight = await timelinePage.evaluate(async () => {
      const response = await fetch('/internal/video/finalize', {
        method:'POST',
        headers:{'Content-Type':'application/json',Authorization:'Bearer '+window.__VIDEO_QA_JWT},
        body:JSON.stringify({action:'reserve',object_path:'00000000-0000-0000-0000-000000000000/00000000-0000-0000-0000-000000000000.webm'}),
      })
      return response.status
    })
    assert.ok([401,403,503].includes(reservationPreflight),
      'foreign owner reservation must never be accepted')
    // Assert the actual browser upload must reserve a permanent key first.
    // Observe real HTTP responses, not a mocked success.
    const videoReservationResponses=[]
    timelinePage.on('response', response => {
      if (response.url().includes('/internal/video/finalize')) {
        videoReservationResponses.push({status:response.status(),method:response.request().method()})
      }
    })
    await timelinePage.locator('input[type="file"][accept*="video/mp4"]').setInputFiles({
      name:'timeline-e2e.webm',mimeType:'video/webm',buffer:bytes,
    })
    await composer.locator('video').waitFor()
    // Keep another selection's metadata unresolved until AFTER this post is
    // confirmed. Submission must invalidate it, or it resurrects an old draft.
    await timelinePage.evaluate(()=>{
      const create=document.createElement.bind(document)
      document.createElement=(tag,...args)=>{
        if(tag!=='video') return create(tag,...args)
        document.createElement=create
        const fake={duration:2,preload:'',src:'',onloadedmetadata:null,onerror:null,removeAttribute(){},load(){}}
        window.__VIDEO_LATE_SELECTION=fake
        return fake
      }
    })
    await timelinePage.locator('input[type="file"][accept*="video/mp4"]').setInputFiles({
      name:'deferred-unposted.webm',mimeType:'video/webm',buffer:bytes,
    })
    await timelinePage.waitForFunction(()=>Boolean(window.__VIDEO_LATE_SELECTION?.onloadedmetadata))
    // Commit through the actual HTTP handler, then drop its TCP connection
    // before headers. Chromium may replay the transport request on its own.
    await composer.getByRole('button',{name:'投稿する'}).click({timeout:20000})
    await composer.getByRole('status').filter({hasText:'動画はアップロード済みです。'}).waitFor()
    await composer.getByRole('button',{name:'投稿する'}).waitFor({state:'visible'})
    await composer.getByText(/動画を投稿できませんでした：/).waitFor()
    assert.ok(interruptedPublication,'the committed response must have been disconnected before headers')
    assert.ok(interruptedInspection,'the first automatic proof must have failed before manual retry')
    const pendingBeforeRetry=await timelinePage.evaluate(()=>JSON.parse(sessionStorage.getItem('poker-id-pending-video-v1')))
    assert.equal(pendingBeforeRetry.content,uploadText)
    const requestsBeforeEdit=videoReservationResponses.length
    await composer.getByPlaceholder('ポーカーについて何を投稿する？').fill(uploadText+' edited')
    await composer.getByRole('button',{name:'投稿する'}).click()
    await composer.getByText(/前回の投稿内容またはアカウントが異なります/).waitFor()
    assert.equal(videoReservationResponses.length,requestsBeforeEdit,'edited retry must not issue a network mutation')
    await composer.getByRole('button',{name:'投稿内容を元に戻す'}).click()
    assert.equal(await composer.getByPlaceholder('ポーカーについて何を投稿する？').inputValue(),uploadText)
    await composer.getByRole('button',{name:'投稿する'}).click()
    try {
      await timelinePage.locator('article').filter({hasText:uploadText}).waitFor({timeout:45000})
    } catch(error) {
      throw new Error('Full Timeline upload/finalize/feed failed: '+JSON.stringify({
        body:(await timelinePage.locator('body').allTextContents()).slice(0,2).map(t=>t.slice(0,1200)),
        errors:timelineErrors
      }),{cause:error})
    }
    assert.equal(await timelinePage.evaluate(()=>sessionStorage.getItem('poker-id-pending-video-v1')),null,
      'confirmed retry clears pending recovery pointer')
    assert.equal(await timelinePage.locator('article').filter({hasText:uploadText}).count(),1,
      'ambiguous finalize retry must show exactly one post')
    assert.equal(interruptedPublication,pendingBeforeRetry.path)
    const requests = finalizeRequests.filter(request => request.path === pendingBeforeRetry.path)
    assert.equal(requests.filter(request => request.action === 'reserve' && request.status === 201).length,1)
    const publications = requests.filter(request => request.action === 'publish')
    assert.equal(publications.filter(request => request.status === 201).length,1)
    assert.ok(publications.slice(1).every(request => request.status === 409),
      'any browser transport replay must take the read-only conflict path')
    assert.ok(requests.some(request => request.action === 'recovery_inspect' && request.status === 200),
      'the browser must recover through a real JWT-backed read-only inspection')
    assert.equal(finalizeRequests.indexOf(publications.at(-1)) < finalizeRequests.findIndex(
      request => request.path === pendingBeforeRetry.path && request.action === 'recovery_inspect'),
      true,'the application must never publish again after starting recovery inspection')
    const foreignProof = await fetch(origin+'/internal/video/finalize',{
      method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+deniedJwt},
      body:JSON.stringify({action:'recovery_inspect',object_path:pendingBeforeRetry.path}),
    })
    assert.equal(foreignProof.status,403,'foreign JWT must not obtain the publication proof')
    await attestedPublication?.verify(pendingBeforeRetry.path)
    await timelinePage.evaluate(()=>window.__VIDEO_LATE_SELECTION.onloadedmetadata())
    await timelinePage.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))))
    assert.equal(await timelinePage.locator('video:not(article video)').count(),0,
      'late pre-submit metadata cannot resurrect an already cleared attachment')
    console.log('PASS: pending pre-submit metadata cannot resurrect attachment after successful retry')
    console.log('PASS: REAL Timeline committed-but-lost finalize response recovers same draft without duplicate publication')
    const uploadedArticle=timelinePage.locator('article').filter({hasText:uploadText})
    // A recovered upload may lack a usable frame. Exercise a real saved JPEG
    // independently of the upload fixture's color and decoder timing.
    await timelinePage.evaluate(async ({owner,path}) => {
      const {rememberLocalVideoPoster} = await import('/src/videoPosterCache.ts')
      const canvas = document.createElement('canvas')
      canvas.width = canvas.height = 24
      const context = canvas.getContext('2d')
      context.fillStyle = '#e24035'
      context.fillRect(0, 0, 24, 24)
      rememberLocalVideoPoster(owner,path,canvas.toDataURL('image/jpeg'))
    }, {owner:ownerId,path:pendingBeforeRetry.path})
    await timelinePage.reload()
    await timelinePage.getByRole('button',{name:'おすすめ'}).click({timeout:20000})
    const savedPoster = uploadedArticle.getByRole('img',{name:'動画のサムネイル'})
    await savedPoster.waitFor({timeout:20000})
    await savedPoster.evaluate(image => image.decode())
    assert.equal(await uploadedArticle.locator('video').count(),0,'saved poster does not mount media')
    console.log('PASS: owner-scoped saved JPEG displayed before any playback')
    await uploadedArticle.getByRole('button',{name:'動画を再生'}).click()
    const uploadedVideo=uploadedArticle.locator('video')
    await uploadedVideo.waitFor({timeout:20000})
    await timelinePage.waitForFunction(text => {
      const article=[...document.querySelectorAll('article')].find(a=>a.textContent?.includes(text))
      const el=article?.querySelector('video')
      return el && el.readyState>=2 && el.videoWidth>0
    },uploadText,{timeout:20000})
    await uploadedVideo.evaluate(el=>el.play())
    await timelinePage.waitForFunction(text => {
      const article=[...document.querySelectorAll('article')].find(a=>a.textContent?.includes(text))
      return article?.querySelector('video')?.currentTime>0
    },uploadText,{timeout:15000})
    // Verify that the actual Blob URL is revoked, not merely detached from DOM.
    const previousBlobUrl = await uploadedVideo.getAttribute('src')
    assert.ok(previousBlobUrl?.startsWith('blob:'), 'playback must use a Blob URL')
    await timelinePage.evaluate(() => {
      window.__VIDEO_QA_REVOKED_URLS = []
      const revoke = URL.revokeObjectURL.bind(URL)
      URL.revokeObjectURL = value => {
        window.__VIDEO_QA_REVOKED_URLS.push(value)
        return revoke(value)
      }
    })
    // Verify the production component drops its in-memory Blob URL on sign-out.
    // The test-only bridge dispatches SIGNED_OUT to the actual React component.
    // This proves client-side URL cleanup, not real GoTrue token revocation.
    await timelinePage.evaluate(() => window.__VIDEO_QA_TRIGGER_SIGN_OUT?.())
    await timelinePage.waitForFunction(text => {
      const article=[...document.querySelectorAll('article')].find(a=>a.textContent?.includes(text))
      return !article || !article.querySelector('video')
    },uploadText,{timeout:20000})
    assert.equal(await timelinePage.locator('article').count(),0,'sign-out must discard the old private feed')
    assert.equal(await uploadedArticle.locator('video').count(),0,
      'authenticated video element must disappear after sign-out')
    const revokedUrls = await timelinePage.evaluate(() => window.__VIDEO_QA_REVOKED_URLS)
    assert.ok(revokedUrls.includes(previousBlobUrl), 'SIGNED_OUT must revoke the exact playback Blob URL')
    console.log('PASS: Chromium React playback Blob URL explicitly revoked on synthetic SIGNED_OUT event')
    console.log('PASS: FULL ACTUAL Timeline.tsx UI video file selection -> real isolated Storage HTTP upload -> real finalize HTTP -> RLS PostgREST feed -> Chromium playback')
    console.log('PASS: ACTUAL Timeline.tsx renders real RLS PostgREST video and Chromium plays it (social dependencies isolated)')
    await timelinePage.close()
    const denied = await browser.newPage()
    await denied.addInitScript(({postId,jwt,anon}) => {
      window.__VIDEO_QA_POST_ID=postId
      window.__VIDEO_QA_JWT=jwt
      window.__VIDEO_QA_ANON=anon
    }, {postId,jwt:deniedJwt,anon})
    await denied.goto(origin+'/tests/video/browser-post-video.html')
    await denied.locator('main[data-feed-loaded="true"]').waitFor({timeout:20000})
    assert.equal(await denied.getByRole('alert').count(),0,'denied feed must complete without query error')
    assert.equal(await denied.locator('[data-testid="timeline-post"][data-post-id="'+postId+'"]').count(),0,'RLS must hide owner post from other user')
    await denied.close()
    console.log('PASS: REAL Chromium actual React PostVideo timeline card -> authenticated server API -> playable video; unauthorized user denied')
  } finally {
    if (browser) await browser.close()
    await new Promise(resolve=>server.close(resolve))
    await vite.close()
  }
}

