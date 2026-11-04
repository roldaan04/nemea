/// <reference types="node" />
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

import { palette } from '@/shared/theme';

import { isotipo, lambda, wordmark } from './logoPaths';

const svgDir = join(__dirname, '../../../../assets/brand/svg');
const readSvg = (name: string) => readFileSync(join(svgDir, name), 'utf8');

/** Colores hex presentes en un SVG, normalizados a mayúsculas. */
const svgColors = (svg: string) =>
  new Set((svg.match(/#[0-9A-Fa-f]{6}\b/g) ?? []).map((c) => c.toUpperCase()));

describe('logoPaths: fidelidad a los SVG maestros', () => {
  it('isotipo', () => {
    const svg = readSvg('isotipo-sobre-oscuro.svg');
    const values = [
      isotipo.viewBox,
      isotipo.rootTransform,
      isotipo.mirrorTransform,
      isotipo.laurelStem,
      `stroke-width="${isotipo.laurelStemWidth}"`,
      isotipo.lambda,
      `stroke-width="${isotipo.lambdaWidth}"`,
      ...isotipo.laurelLeaves.flatMap((leaf) => [leaf.transform, leaf.d]),
    ];
    for (const value of values) expect(svg).toContain(value);
    expect(svgColors(svg)).toEqual(new Set([palette.text, palette.primary]));
  });

  it('lambda', () => {
    const svg = readSvg('lambda-sobre-oscuro.svg');
    for (const value of [lambda.viewBox, lambda.transform, lambda.d]) {
      expect(svg).toContain(value);
    }
    expect(svgColors(svg)).toEqual(new Set([palette.primary]));
  });

  it('wordmark', () => {
    const svg = readSvg('wordmark-sobre-oscuro.svg');
    for (const value of [
      wordmark.viewBox,
      wordmark.transform,
      wordmark.letters,
      wordmark.lambdaPoints,
    ]) {
      expect(svg).toContain(value);
    }
    expect(svgColors(svg)).toEqual(new Set([palette.text, palette.primary]));
  });
});
