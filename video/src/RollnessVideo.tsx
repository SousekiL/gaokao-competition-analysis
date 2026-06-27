import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile} from 'remotion';
import {sceneList} from './scenes';
import {BG} from './theme';

const FPS = 30;
const sec = (s: number) => Math.round(s * FPS);

export const scenes = sceneList.map((s) => ({
  name: s.name,
  dur: sec(s.durSec),
}));

export const totalFrames = scenes.reduce((sum, s) => sum + s.dur, 0);

export const RollnessVideo = () => {
  let from = 0;
  return (
    <AbsoluteFill style={{backgroundColor: BG}}>
      <Audio src={staticFile('voiceover.m4a')} volume={0.92} />
      {sceneList.map((scene, i) => {
        const start = from;
        from += scenes[i].dur;
        const Component = scene.Component;
        return (
          <Sequence key={scene.name} from={start} durationInFrames={scenes[i].dur}>
            <Component />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
