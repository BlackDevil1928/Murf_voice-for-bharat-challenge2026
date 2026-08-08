'use client';

import { useState, useEffect } from 'react';
import { useTheme } from 'next-themes';
import { AnimatePresence, motion } from 'motion/react';
import { useSessionContext, useAgent } from '@livekit/components-react';
import type { AppConfig } from '@/app-config';
import { AgentSessionView_01 } from '@/components/agents-ui/blocks/agent-session-view-01';
import { WelcomeView } from '@/components/app/welcome-view';

const MotionWelcomeView = motion.create(WelcomeView);
const MotionSessionView = motion.create(AgentSessionView_01);

const VIEW_MOTION_PROPS = {
  variants: {
    visible: {
      opacity: 1,
    },
    hidden: {
      opacity: 0,
    },
  },
  initial: 'hidden',
  animate: 'visible',
  exit: 'hidden',
  transition: {
    duration: 0.5,
    ease: 'linear',
  },
};

function StateOverlay() {
  const agent = useAgent();
  const agentState = agent?.state;

  if (!agentState) return null;

  return (
    <div className="fixed top-10 left-1/2 -translate-x-1/2 z-50 glass-cyber rounded-full px-6 py-3 flex items-center gap-3">
      {agentState === 'initializing' && (
        <>
          <div className="h-4 w-4 rounded-full border-2 border-neon-cyan border-t-transparent animate-spin" />
          <span className="text-sm font-medium">Connecting...</span>
        </>
      )}
      {agentState === 'listening' && (
        <>
          <div className="h-3 w-3 rounded-full bg-neon-cyan animate-pulse" />
          <span className="text-sm font-medium">Listening to you...</span>
        </>
      )}
      {agentState === 'thinking' && (
        <>
          <div className="flex gap-1">
            <span className="h-1.5 w-1.5 rounded-full bg-neon-cyan animate-bounce" style={{ animationDelay: '0ms' }} />
            <span className="h-1.5 w-1.5 rounded-full bg-neon-cyan animate-bounce" style={{ animationDelay: '150ms' }} />
            <span className="h-1.5 w-1.5 rounded-full bg-neon-cyan animate-bounce" style={{ animationDelay: '300ms' }} />
          </div>
          <span className="text-sm font-medium">Thinking...</span>
        </>
      )}
      {agentState === 'speaking' && (
        <>
          <svg className="h-4 w-4 text-neon-cyan animate-pulse" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.536 8.464a5 5 0 010 7.072m2.828-9.9a9 9 0 010 12.728M5 10v4a2 2 0 002 2h2.586l3.707 3.707A1 1 0 0015 19V5a1 1 0 00-1.707-.707L9.586 8H7a2 2 0 00-2 2z" />
          </svg>
          <span className="text-sm font-medium">Maya is speaking...</span>
        </>
      )}
    </div>
  );
}

interface ViewControllerProps {
  appConfig: AppConfig;
}

export function ViewController({ appConfig }: ViewControllerProps) {
  const { isConnected, start } = useSessionContext();
  const { resolvedTheme } = useTheme();
  const [hasConnected, setHasConnected] = useState(false);

  useEffect(() => {
    if (isConnected) {
      setHasConnected(true);
    }
  }, [isConnected]);

  return (
    <AnimatePresence mode="wait">
      {/* Welcome view */}
      {!isConnected && !hasConnected && (
        <MotionWelcomeView
          key="welcome"
          {...VIEW_MOTION_PROPS}
          startButtonText={appConfig.startButtonText}
          onStartCall={start}
        />
      )}
      {/* Session view */}
      {isConnected && (
        <motion.div key="session-view" {...VIEW_MOTION_PROPS} className="fixed inset-0">
          <StateOverlay />
          <AgentSessionView_01
            supportsChatInput={appConfig.supportsChatInput}
            supportsVideoInput={appConfig.supportsVideoInput}
            supportsScreenShare={appConfig.supportsScreenShare}
            isPreConnectBufferEnabled={appConfig.isPreConnectBufferEnabled}
            audioVisualizerType={appConfig.audioVisualizerType}
            audioVisualizerColor={
              resolvedTheme === 'dark'
                ? appConfig.audioVisualizerColorDark
                : appConfig.audioVisualizerColor
            }
            audioVisualizerColorShift={appConfig.audioVisualizerColorShift}
            audioVisualizerBarCount={appConfig.audioVisualizerBarCount}
            audioVisualizerGridRowCount={appConfig.audioVisualizerGridRowCount}
            audioVisualizerGridColumnCount={appConfig.audioVisualizerGridColumnCount}
            audioVisualizerRadialBarCount={appConfig.audioVisualizerRadialBarCount}
            audioVisualizerRadialRadius={appConfig.audioVisualizerRadialRadius}
            audioVisualizerWaveLineWidth={appConfig.audioVisualizerWaveLineWidth}
            className="h-full w-full"
          />
        </motion.div>
      )}
      {/* Call Ended view */}
      {!isConnected && hasConnected && (
        <motion.div
          key="ended"
          {...VIEW_MOTION_PROPS}
          className="fixed inset-0 flex flex-col items-center justify-center gap-6 text-center"
        >
          <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,oklch(0.82_0.16_85/0.1)_0%,var(--background)_70%)] pointer-events-none" />
          <h2 className="text-3xl font-black tracking-tight cyber-gradient-text z-10 md:text-5xl">
            Call Ended
          </h2>
          <button
            onClick={() => {
              setHasConnected(false);
            }}
            className="z-10 neon-border rounded-full px-8 py-3 font-bold uppercase tracking-widest text-neon-cyan hover:bg-neon-cyan/10 transition-colors"
          >
            Start New Call
          </button>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
