export function intro(node, account, storage=localStorage) {
  node.hidden=true
  if (!account || account.firstVisit !== true || !account.id || account.dismissed !== false) return
  const key='bubbles.intro.'+account.id
  try { if (storage.getItem(key)) return } catch { return }
  node.querySelector('[data-dismiss]').onclick=async () => {
    node.hidden=true
    try { storage.setItem(key,'1') } catch {}
    if (account.dismiss) {
      try { await account.dismiss() }
      catch { node.dispatchEvent(new Event('dismiss-pending')) }
    }
  }
  node.hidden=false
}
export async function subscribe(publicKey,save,nav=navigator,permission=Notification) {
  if (await permission.requestPermission() !== 'granted') return false
  await nav.serviceWorker.register('./sw.js')
  const reg=await nav.serviceWorker.ready
  const sub=await reg.pushManager.getSubscription() ||
    await reg.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:publicKey})
  await save(sub.toJSON())
  return true
}
