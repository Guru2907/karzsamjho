import { Outlet, Route, Routes } from 'react-router-dom'
import { PhoneOnly } from '@/components/PhoneOnly'
import { TopBar } from '@/components/TopBar'
import { Toaster } from '@/components/ui/sonner'
import { useIsPhone } from '@/lib/useIsPhone'
import AppHome from '@/pages/AppHome'
import CaseDetail from '@/pages/CaseDetail'
import Cases from '@/pages/Cases'
import Check from '@/pages/Check'
import How from '@/pages/How'
import Join from '@/pages/Join'
import Landing from '@/pages/Landing'
import NotFound from '@/pages/NotFound'
import Partners from '@/pages/Partners'
import SiteLayout from '@/site/SiteLayout'

// Two front doors in one app (D47):
// - the public website (/, /how, /partners, /join and its own 404) with its own layout in web/src/site/;
// - the PWA (/app, /check, /cases) with the app top bar. The PWA never links to the website,
//   and the website never opens the PWA on a laptop: it shows a QR for the phone (D57).
// The PWA itself is for the phone only (D63): on a laptop its pages are not drawn at all, so no app
// code runs there; the laptop gets the QR screen.

function AppLayout() {
  const phone = useIsPhone()
  if (!phone) {
    return (
      <div className="min-h-svh bg-background text-foreground">
        <PhoneOnly />
      </div>
    )
  }
  return (
    <div className="min-h-svh bg-background text-foreground">
      <TopBar />
      <main className="mx-auto w-full max-w-5xl px-4 py-8">
        <Outlet />
      </main>
    </div>
  )
}

export default function App() {
  return (
    <>
      <Routes>
        <Route element={<SiteLayout />}>
          <Route path="/" element={<Landing />} />
          <Route path="/how" element={<How />} />
          <Route path="/partners" element={<Partners />} />
          <Route path="/join" element={<Join />} />
          <Route path="*" element={<NotFound />} />
        </Route>
        <Route element={<AppLayout />}>
          <Route path="/app" element={<AppHome />} />
          <Route path="/check" element={<Check />} />
          <Route path="/cases" element={<Cases />} />
          <Route path="/cases/:id" element={<CaseDetail />} />
        </Route>
      </Routes>
      <Toaster />
    </>
  )
}
