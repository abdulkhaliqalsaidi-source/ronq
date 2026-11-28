/**
 * Open or trigger a browser download for a Blob fetched via an authenticated API client.
 */
export function openBlobDownload(blob, filename = '') {
  const url = URL.createObjectURL(blob)
  if (filename) {
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    document.body.appendChild(link)
    link.click()
    link.remove()
    setTimeout(() => URL.revokeObjectURL(url), 10000)
    return
  }

  const win = window.open(url, '_blank', 'noopener,noreferrer')
  if (!win) {
    const link = document.createElement('a')
    link.href = url
    link.target = '_blank'
    link.click()
  }
  setTimeout(() => URL.revokeObjectURL(url), 60000)
}
