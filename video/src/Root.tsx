import {Composition} from 'remotion';
import {RollnessVideo, totalFrames} from './RollnessVideo';

export const RemotionRoot = () => {
  return (
    <Composition
      id="RollnessVideo"
      component={RollnessVideo}
      width={1080}
      height={1920}
      fps={30}
      durationInFrames={totalFrames}
    />
  );
};
