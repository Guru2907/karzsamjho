import { ArrowUpRight, Send } from 'lucide-react'
import { buttonVariants } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog'
import { BOT_DEMO_URL } from '@/lib/bot'

// "Try it on Telegram" (D64). The bot is the borrower's tool and anyone may open it, so a visitor can
// try the real thing in one tap, with a sample loan ad.
// - on a phone or tablet: the button opens the bot;
// - on a laptop: a window with a QR for the phone, and a link, because Telegram works on laptops too.
// Same finger-or-mouse rule and same wrappers as AppQr.tsx.

const LABEL = 'Try it on Telegram'

export function TryTelegram({ className = 'h-16 px-8 text-lg' }: { className?: string }) {
  const look = buttonVariants({ variant: 'outline', className })
  return (
    <>
      <span className="pointer-coarse:hidden">
        <Dialog>
          <DialogTrigger className={look}>
            <Send className="size-4" aria-hidden />
            {LABEL}
          </DialogTrigger>
          <DialogContent className="sm:max-w-md">
            <DialogHeader>
              <DialogTitle>Try KarzSamjho on Telegram</DialogTitle>
              <DialogDescription>
                Scan the code with your phone and tap Start. You get a sample loan ad, the card and the Hindi voice.
              </DialogDescription>
            </DialogHeader>
            {/* Cream in dark mode too: cameras misread light-on-dark codes. */}
            <img
              src="/qr-telegram.png"
              alt="QR code that opens the KarzSamjho Telegram bot"
              width={820}
              height={820}
              className="mx-auto size-72 max-w-full rounded-lg border border-border"
            />
            <a
              href={BOT_DEMO_URL}
              target="_blank"
              rel="noreferrer"
              className={buttonVariants({ variant: 'outline', className: 'h-12 w-full text-base' })}
            >
              Open Telegram on this computer
              <ArrowUpRight className="size-4" aria-hidden />
            </a>
          </DialogContent>
        </Dialog>
      </span>
      <span className="hidden pointer-coarse:inline-flex">
        <a href={BOT_DEMO_URL} target="_blank" rel="noreferrer" className={look}>
          <Send className="size-4" aria-hidden />
          {LABEL}
        </a>
      </span>
    </>
  )
}
