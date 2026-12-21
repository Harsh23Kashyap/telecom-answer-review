import type { StudyData } from "./data";

export interface Question {
  qid: string;
  question: string;
  options: [number, string][];
  answer: number;
  features: { category: string; release: string; wh_word: string; option_reference: string; n_options: string };
  phi2_correct: boolean;
  colbert_top1: number;
  colbert_scores: number[];
  colbert_rank_low: number;
  colbert_low42: boolean;
  human_recall: number | null;
  cite: { status: string; answer: number | null; chunk: number | null; chunk_mismatch: boolean | null; correct: boolean | null };
  forced: { answer: number | null; correct: boolean };
  nocontext: { answer: number | null; correct: boolean };
  a4_declined: number;
}

export interface Study extends StudyData {
  runs: { cite: string; forced: string; nocontext: string };
  questions: Question[];
}
