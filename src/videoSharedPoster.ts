import { supabase } from './supabase'

export const SHARED_VIDEO_POSTERS = import.meta.env.VITE_VIDEO_SHARED_POSTERS_ENABLED === 'true'
export const VIDEO_POSTER_BACKFILL = SHARED_VIDEO_POSTERS &&
  import.meta.env.VITE_VIDEO_SHARED_POSTER_BACKFILL_ENABLED === 'true'
const JPEG_PREFIX = 'data:image/jpeg;base64,'
const MAX_JPEG_BASE64 = 21848

export function boundedVideoPoster(canvas: HTMLCanvasElement): string {
  const scale = Math.min(1, 320 / Math.max(canvas.width, canvas.height))
  const output = document.createElement('canvas')
  output.width = Math.max(1, Math.round(canvas.width * scale))
  output.height = Math.max(1, Math.round(canvas.height * scale))
  const context = output.getContext('2d')
  if (!context) return ''
  context.drawImage(canvas, 0, 0, output.width, output.height)
  for (const quality of [0.68, 0.50, 0.34]) {
    const jpeg = output.toDataURL('image/jpeg', quality)
    if (jpeg.startsWith(JPEG_PREFIX) && jpeg.length <= JPEG_PREFIX.length + MAX_JPEG_BASE64) return jpeg
  }
  return ''
}

export async function loadSharedVideoPoster(postId: string, path: string): Promise<string> {
  const { data, error } = await supabase.from('video_posters')
    .select('jpeg_base64').eq('post_id', postId).eq('video_path', path).maybeSingle()
  if (error || !data || typeof data.jpeg_base64 !== 'string' ||
      data.jpeg_base64.length > MAX_JPEG_BASE64 || !/^[A-Za-z0-9+/]+={0,2}$/.test(data.jpeg_base64)) return ''
  return JPEG_PREFIX + data.jpeg_base64
}

export async function saveSharedVideoPoster(postId: string, path: string, jpeg: string): Promise<void> {
  if (!SHARED_VIDEO_POSTERS || !jpeg.startsWith(JPEG_PREFIX)) return
  const jpegBase64 = jpeg.slice(JPEG_PREFIX.length)
  if (!jpegBase64 || jpegBase64.length > MAX_JPEG_BASE64) return
  const { error } = await supabase.from('video_posters').upsert({
    post_id: postId, video_path: path, jpeg_base64: jpegBase64,
  }, { onConflict: 'post_id', ignoreDuplicates: true })
  if (error) throw error
}
