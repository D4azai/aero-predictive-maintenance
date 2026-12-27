import {test,expect} from 'vitest';
import {pages,pageFromHash} from './navigation';
test('every page survives direct URL navigation',()=>{for(const page of pages)expect(pageFromHash('#'+encodeURIComponent(page))).toBe(page)});
test('unknown and malformed routes recover to fleet',()=>{expect(pageFromHash('#missing')).toBe('Fleet Overview');expect(pageFromHash('#%')).toBe('Fleet Overview')});
