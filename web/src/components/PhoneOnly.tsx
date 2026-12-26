import { Smartphone } from 'lucide-react'

// The helper app is for the phone only (D63). A laptop or desktop that opens /app, /check or /cases
// gets this screen: the QR to scan, nothing of the app.
// How a phone is told from a laptop: see web/src/lib/useIsPhone.ts.
// This is a sign on the door, not a lock: the limits on the server (D62) count every caller.

/** What a laptop sees in place of the helper app. */
export function PhoneOnly() {
  return (
    <main className="mx-auto flex min-h-svh w-full max-w-md flex-col items-center justify-center gap-6 px-6 py-10 text-center">
      <p className="text-xl font-semibold tracking-tight">
        <span>Karz</span>
        <span className="text-primary">Samjho</span>
      </p>
      <Smartphone className="size-8 text-primary" aria-hidden />
      <h1 className="text-2xl font-semibold tracking-tight text-foreground">The helper app works on your phone</h1>
      {/* The QR keeps its cream background in dark mode too: cameras misread light-on-dark codes. */}
      <img
        src="/qr-app.png"
        alt="QR code that opens the KarzSamjho helper app on a phone"
        width={984}
        height={984}
        className="size-72 max-w-full rounded-lg border border-border"
      />
      <p className="text-base text-muted-foreground">
        Point your phone camera at the code. The helper app opens there, and you can install it with one tap.
      </p>
    </main>
  )
}
