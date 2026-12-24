import { subtractDecimals } from '../decimals';

describe('one decimal less another', () => {
  it.each([
    ['12', '5', '7'],
    ['0.3', '0.1', '0.2'],
    ['10.5', '0.25', '10.25'],
    ['1', '1.0000', '0'],
    ['2', '5.5', '-3.5'],
    ['-2', '-5', '3'],
    ['1000000000.0001', '0.0002', '999999999.9999'],
  ])('%s less %s is %s', (from, less, difference) => {
    expect(subtractDecimals(from, less)).toBe(difference);
  });

  it('says nothing about what is not a number', () => {
    expect(subtractDecimals('', '1')).toBeNull();
    expect(subtractDecimals('1', '1,5')).toBeNull();
  });
});
