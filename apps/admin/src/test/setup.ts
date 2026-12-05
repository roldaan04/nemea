import * as matchers from '@testing-library/jest-dom/matchers';
import { expect } from 'vitest';

expect.extend(matchers);
// Con `globals: true`, Vitest 5 expone un `expect` global distinto del importado: se extienden los dos.
(globalThis as { expect?: typeof expect }).expect?.extend(matchers);
