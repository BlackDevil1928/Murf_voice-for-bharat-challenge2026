'use client';

import { useEffect, useState } from 'react';
import { useTheme } from 'next-themes';
import { AnimatePresence, motion } from 'motion/react';
import { useAgent, useSessionContext } from '@livekit/components-react';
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
    <div className="glass-cyber fixed top-10 left-1/2 z-50 flex -translate-x-1/2 items-center gap-3 rounded-full px-6 py-3">
      {agentState === 'initializing' && (
        <>
          <div className="border-neon-cyan h-4 w-4 animate-spin rounded-full border-2 border-t-transparent" />
          <span className="text-sm font-medium">Connecting...</span>
        </>
      )}
      {agentState === 'listening' && (
        <>
          <div className="bg-neon-cyan h-3 w-3 animate-pulse rounded-full" />
          <span className="text-sm font-medium">Listening to you...</span>
        </>
      )}
      {agentState === 'thinking' && (
        <>
          <div className="flex gap-1">
            <span
              className="bg-neon-cyan h-1.5 w-1.5 animate-bounce rounded-full"
              style={{ animationDelay: '0ms' }}
            />
            <span
              className="bg-neon-cyan h-1.5 w-1.5 animate-bounce rounded-full"
              style={{ animationDelay: '150ms' }}
            />
            <span
              className="bg-neon-cyan h-1.5 w-1.5 animate-bounce rounded-full"
              style={{ animationDelay: '300ms' }}
            />
          </div>
          <span className="text-sm font-medium">Thinking...</span>
        </>
      )}
      {agentState === 'speaking' && (
        <>
          <svg
            className="text-neon-cyan h-4 w-4 animate-pulse"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M15.536 8.464a5 5 0 010 7.072m2.828-9.9a9 9 0 010 12.728M5 10v4a2 2 0 002 2h2.586l3.707 3.707A1 1 0 0015 19V5a1 1 0 00-1.707-.707L9.586 8H7a2 2 0 00-2 2z"
            />
          </svg>
          <span className="text-sm font-medium">Agent is speaking...</span>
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
          <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_center,oklch(0.82_0.16_85/0.1)_0%,var(--background)_70%)]" />
          <h2 className="cyber-gradient-text z-10 text-3xl font-black tracking-tight md:text-5xl">
            Call Ended
          </h2>
          <button
            onClick={() => {
              setHasConnected(false);
            }}
            className="neon-border text-neon-cyan hover:bg-neon-cyan/10 z-10 rounded-full px-8 py-3 font-bold tracking-widest uppercase transition-colors"
          >
            Start New Call
          </button>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
