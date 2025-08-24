Minimize
  obj: y1 + y2 + y3

Subject To
  item1: x11 + x21 + x31 = 1
  item2: x12 + x22 + x32 = 1
  item3: x13 + x23 + x33 = 1

  bin1: 2 x11 + 2 x12 + 4 x13 - 5 y1 <= 0
  bin2: 2 x21 + 2 x22 + 4 x23 - 5 y2 <= 0
  bin3: 2 x31 + 2 x32 + 4 x33 - 5 y3 <= 0

Binary
  x11 x12 x13
  x21 x22 x23
  x31 x32 x33
  y1 y2 y3

End
