import { Button } from '@/components/ui/button';

function RupeeIcon() {
  return (
    <div className="relative mb-6">
      {/* Outer glow ring */}
      <div className="animate-cyber-glow absolute inset-0 -m-4 rounded-full" />
      <div className="border-neon-cyan bg-background/50 animate-float relative flex h-16 w-16 items-center justify-center rounded-full border-2 shadow-[0_0_15px_rgb(var(--glow-cyan)/0.5)] backdrop-blur-md">
        <span className="from-neon-cyan to-neon-magenta bg-gradient-to-br bg-clip-text text-4xl font-bold text-transparent">
          ₹
        </span>
      </div>
    </div>
  );
}

function WarmBackground() {
  return (
    <div className="pointer-events-none absolute inset-0 overflow-hidden">
      {/* Warm gradient background */}
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,oklch(0.82_0.16_85/0.1)_0%,var(--background)_100%)]" />
      {/* Scanline overlay */}
      <div className="cyber-scanline absolute inset-0 opacity-30" />
      {/* Top warm line */}
      <div className="via-neon-cyan absolute top-0 left-0 h-px w-full bg-gradient-to-r from-transparent to-transparent opacity-40" />
    </div>
  );
}

function PoweredByBar() {
  return (
    <div className="fixed bottom-5 left-0 flex w-full items-center justify-center">
      <div className="glass-cyber flex items-center gap-3 rounded-full px-5 py-2">
        <p className="text-muted-foreground text-xs tracking-wider uppercase">
          Powered by{' '}
          <a
            target="_blank"
            rel="noopener noreferrer"
            href="https://murf.ai"
            className="text-neon-cyan hover:text-neon-magenta font-semibold transition-colors"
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
    <div
      ref={ref}
      className="relative flex min-h-screen w-full flex-col items-center justify-center"
    >
      <WarmBackground />

      <section className="relative z-10 flex flex-col items-center justify-center px-4 text-center">
        <RupeeIcon />

        <h1 className="cyber-gradient-text mb-2 text-4xl font-black tracking-tight md:text-5xl">
          RupeeWise AI
        </h1>

        <p className="neon-text-cyan mb-6 text-lg font-medium tracking-wide">
          Your AI Financial Assistant
        </p>

        <div className="mb-6 flex flex-wrap justify-center gap-2">
          {['Banking', 'UPI Payments', 'Loans', 'PM Schemes'].map((feature) => (
            <span
              key={feature}
              className="glass-cyber text-foreground/80 rounded-full px-4 py-1.5 text-sm font-medium"
            >
              {feature}
            </span>
          ))}
        </div>

        <p className="text-muted-foreground max-w-md text-base leading-relaxed">
          Ask about savings accounts, UPI safety, loan eligibility, government schemes & more.
        </p>

        <Button
          size="lg"
          onClick={onStartCall}
          className="neon-border group text-neon-cyan hover:bg-neon-cyan/10 relative mt-8 w-72 cursor-pointer overflow-hidden rounded-full border-2 bg-transparent text-sm font-bold tracking-widest uppercase transition-all duration-300 hover:shadow-[0_0_30px_rgb(var(--glow-cyan)/0.3)] active:scale-95"
        >
          <span className="relative z-10 flex items-center gap-2">
            <span className="bg-neon-cyan animate-neon-pulse inline-block h-2 w-2 rounded-full" />
            {startButtonText}
          </span>
        </Button>
      </section>

      <PoweredByBar />
    </div>
  );
};
