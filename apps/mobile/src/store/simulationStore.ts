import {
  Diagram2DSpec,
  InterruptContext,
  ManimAssetSpec,
  Simulation3DSpec,
} from "@apollon/schemas";
import { useEffect, useState } from "react";

interface SimulationStoreState {
  activeDiagram: Diagram2DSpec | null;
  activeSimulation: Simulation3DSpec | null;
  manimAsset: ManimAssetSpec | null;
  playbackProgress: number;
  isPlaying: boolean;
  selectedObjectId: string | null;
  pendingDiagramInterrupt: InterruptContext | null;
}

const state: SimulationStoreState = {
  activeDiagram: null,
  activeSimulation: null,
  manimAsset: null,
  playbackProgress: 0,
  isPlaying: true,
  selectedObjectId: null,
  pendingDiagramInterrupt: null,
};

const listeners = new Set<() => void>();

function notify() {
  for (const fn of listeners) {
    fn();
  }
}

export const simulationStore = {
  getState(): SimulationStoreState {
    return { ...state };
  },
  setDiagram(diagram: Diagram2DSpec) {
    state.activeDiagram = diagram;
    notify();
  },
  setSimulation(sim: Simulation3DSpec, diagram?: Diagram2DSpec) {
    state.activeSimulation = sim;
    if (diagram) {
      state.activeDiagram = diagram;
    }
    state.selectedObjectId = sim.objects[0]?.id ?? null;
    notify();
  },
  setManimAsset(asset: ManimAssetSpec | null) {
    state.manimAsset = asset;
    notify();
  },
  setPlayback(progress: number, isPlaying?: boolean) {
    state.playbackProgress = Math.max(0, Math.min(1, progress));
    if (typeof isPlaying === "boolean") {
      state.isPlaying = isPlaying;
    }
    notify();
  },
  setSelectedObject(id: string | null) {
    state.selectedObjectId = id;
    notify();
  },
  setPendingInterrupt(ctx: InterruptContext | null) {
    state.pendingDiagramInterrupt = ctx;
    notify();
  },
};

export function useSimulationStore(): SimulationStoreState {
  const [snapshot, setSnapshot] = useState<SimulationStoreState>(() => simulationStore.getState());
  useEffect(() => {
    const listener = () => setSnapshot(simulationStore.getState());
    listeners.add(listener);
    return () => {
      listeners.delete(listener);
    };
  }, []);
  return snapshot;
}
