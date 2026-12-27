import { buildCompleteMeBrief } from '../../avatar-ai-core.mjs';
import { completeMeCommand } from '../../bubbles-complete-me.mjs';

try {
  const text = buildCompleteMeBrief(process.argv.slice(2).join(' '));
  if (!text || !completeMeCommand(text)?.goal) {
    throw new Error('Enter a project focus of 1 to 180 characters.');
  }
  console.log(text);
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
