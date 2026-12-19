# USB Protocol — Jungle Leopard (VID_33C3 PID_7792)

Fonte: descritores injetados/capturados (USBPcap, frame 26/28 da captura de teste).

## Device descriptor (18 bytes)

```
12 01 00 02 02 02 01 00 40 | c3 33 92 77 | 00 02 | 01 02 03 01
```
| Campo | Valor |
|-------|-------|
| bcdUSB | 0x0200 |
| bDeviceClass/SubClass/Protocol | 0x02 / 0x02 / 0x00 (CDC) |
| bMaxPacketSize0 | 64 |
| idVendor / idProduct | 0x33C3 / 0x7792 |
| bcdDevice | 0x0200 |
| iManufacturer / iProduct / iSerial | 1 / 2 / 3 |
| bNumConfigurations | 1 |

## Configuration descriptor (67 bytes)

```
09 02 43 00 02 01 00 c0 32   (total 0x0043=67, 2 interfaces, bus-powered+c0? self-bit clear, 0x32 = 100 mA*2)
09 04 00 00 01 02 02 01 00   (IF0 CDC control, 1 EP)
05 24 00 10 01               (CDC header, bcdCDC 0x0110)
05 24 01 00 01               (ACM)
04 24 02 02                  (AC management)
05 24 06 00 01               (union: master IF0, slave IF1)
07 05 81 03 08 00 ff         (EP 0x81 IN interrupt, maxPacket 8, interval 0xFF... bInterval=0xFF? ver dump)
09 04 01 00 02 0a 00 00 00   (IF1 CDC data, 2 EPs)
07 05 01 02 00 02 00         (EP 0x01 OUT bulk, maxPacket 512)
07 05 82 02 00 02 00         (EP 0x82 IN bulk, maxPacket 512)
```

Nota: o dump bruto do frame 28 mostra `... 07 05 81 03 08 00 ff ...`;
o byte `ff` final desse descritor é o bInterval conforme capturado.

## Conclusão

- Apenas interfaces CDC. Sem HID, sem vendor-specific, sem isochronous.
- Todo o tráfego útil usa EP01 OUT (bulk) e EP82 IN (bulk).
- EP81 (interrupt IN, 8 B) não transportou dados nas capturas analisadas
  (provavelmente CDC notifications; não observadas).
