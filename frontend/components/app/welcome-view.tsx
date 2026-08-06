import { Button } from '@/components/ui/button';

function CyberMicIcon() {
  return (
    <div className="relative mb-6">
      {/* Outer glow ring */}
      <div className="absolute inset-0 -m-4 rounded-full animate-cyber-glow" />
      <div className="relative">
        <svg
          width="72"
          height="72"
          viewBox="0 0 72 72"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          className="animate-float drop-shadow-[0_0_15px_rgb(var(--glow-cyan)/0.5)]"
        >
          {/* Mic body */}
          <rect x="26" y="10" width="20" height="32" rx="10" stroke="url(#cyber-grad)" strokeWidth="2.5" fill="none" />
          {/* Mic stand */}
          <path d="M18 38C18 47.941 26.059 56 36 56C45.941 56 54 47.941 54 38" stroke="url(#cyber-grad)" strokeWidth="2.5" strokeLinecap="round" fill="none" />
          <line x1="36" y1="56" x2="36" y2="64" stroke="url(#cyber-grad)" strokeWidth="2.5" strokeLinecap="round" />
          <line x1="28" y1="64" x2="44" y2="64" stroke="url(#cyber-grad)" strokeWidth="2.5" strokeLinecap="round" />
          {/* Sound waves */}
          <path d="M14 30C14 30 10 34 10 38C10 42 14 46 14 46" stroke="var(--neon-cyan)" strokeWidth="1.5" strokeLinecap="round" opacity="0.5" className="animate-neon-pulse" />
          <path d="M58 30C58 30 62 34 62 38C62 42 58 46 58 46" stroke="var(--neon-magenta)" strokeWidth="1.5" strokeLinecap="round" opacity="0.5" className="animate-neon-pulse" style={{ animationDelay: '0.5s' }} />
          <defs>
            <linearGradient id="cyber-grad" x1="10" y1="10" x2="62" y2="64" gradientUnits="userSpaceOnUse">
              <stop stopColor="var(--neon-cyan)" />
              <stop offset="1" stopColor="var(--neon-magenta)" />
            </linearGradient>
          </defs>
        </svg>
      </div>
    </div>
  );
}

function CyberGrid() {
  return (
    <div className="pointer-events-none absolute inset-0 overflow-hidden">
      {/* Grid background */}
      <div className="cyber-grid-bg absolute inset-0 opacity-40" />
      {/* Scanline overlay */}
      <div className="cyber-scanline absolute inset-0" />
      {/* Gradient vignette */}
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_0%,var(--background)_70%)]" />
      {/* Top neon line */}
      <div className="absolute top-0 left-0 h-px w-full bg-gradient-to-r from-transparent via-neon-cyan to-transparent opacity-40" />
      {/* Bottom neon line */}
      <div className="absolute bottom-0 left-0 h-px w-full bg-gradient-to-r from-transparent via-neon-magenta to-transparent opacity-40" />
    </div>
  );
}

function StatusBar() {
  return (
    <div className="fixed bottom-5 left-0 flex w-full items-center justify-center">
      <div className="glass-cyber flex items-center gap-3 rounded-full px-5 py-2">
        <div className="relative flex h-2 w-2">
          <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-neon-green opacity-75" />
          <span className="relative inline-flex h-2 w-2 rounded-full bg-neon-green" />
        </div>
        <p className="font-mono text-xs tracking-wider text-muted-foreground uppercase">
          System Online
          <span className="mx-2 text-border">|</span>
          Neural Link Ready
          <span className="mx-2 text-border">|</span>
          <a
            target="_blank"
            rel="noopener noreferrer"
            href="https://murf.ai"
            className="text-neon-cyan transition-colors hover:text-neon-magenta"
          >
            Murf Falcon TTS
          </a>
        </p>
      </div>
    </div>
  );
}

interface WelcomeViewProps {
  startButtonText: string;
  onStartCall: () => void;
}

export const WelcomeView = ({
  startButtonText,
  onStartCall,
  ref,
}: React.ComponentProps<'div'> & WelcomeViewProps) => {
  return (
    <div ref={ref} className="relative">
      <CyberGrid />

      <section className="relative z-10 flex flex-col items-center justify-center text-center">
        <CyberMicIcon />

        <h1 className="cyber-gradient-text mb-2 font-mono text-3xl font-black tracking-widest uppercase md:text-4xl">
          Financial Services Voice AI
        </h1>

        <p className="neon-text-cyan mb-1 font-mono text-sm tracking-wider opacity-70">
          &#47;&#47; Maya — Native Hindi AI Financial Assistant (Murf Divya Voice)
        </p>

        <p className="max-w-md text-muted-foreground text-sm leading-relaxed">
          Ask about Banking, UPI, Micro-loans, Savings, PM Schemes & Insurance.
          <br />
          Powered by Murf Falcon Indian Voice (Pooja).
        </p>

        <Button
          size="lg"
          onClick={onStartCall}
          className="neon-border group relative mt-8 w-72 cursor-pointer overflow-hidden rounded-full border-2 bg-transparent font-mono text-sm font-bold tracking-widest uppercase text-neon-cyan transition-all duration-300 hover:bg-neon-cyan/10 hover:shadow-[0_0_30px_rgb(var(--glow-cyan)/0.3)] active:scale-95"
        >
          <span className="relative z-10 flex items-center gap-2">
            <span className="inline-block h-2 w-2 rounded-full bg-neon-cyan animate-neon-pulse" />
            {startButtonText}
          </span>
        </Button>

        <p className="mt-4 font-mono text-xs text-muted-foreground/50 tracking-wider">
          [ PRESS TO INITIALIZE VOICE LINK ]
        </p>
      </section>

      <StatusBar />
    </div>
  );
};
