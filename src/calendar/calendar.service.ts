import { Injectable } from '@nestjs/common';
import { PrismaService } from '../prisma/prisma.service';

function formatLocalDateTime(date: Date, time: string) {
  const datePart = date.toISOString().slice(0, 10).replace(/-/g, '');
  const timePart = time.replace(':', '');
  return `${datePart}T${timePart}00`;
}

@Injectable()
export class CalendarService {
  constructor(private prisma: PrismaService) {}

  async generateIcsFile(userId: string): Promise<string> {
    const shifts = await this.prisma.schedule.findMany({ where: { userId, status: 'PUBLISHED' } });

    let icsContent = [
      'BEGIN:VCALENDAR',
      'VERSION:2.0',
      'PRODID:-//Zarzadzanie Harmonogramem//PL',
      'CALSCALE:GREGORIAN',
      'BEGIN:VTIMEZONE',
      'TZID:Europe/Warsaw',
      'X-LIC-LOCATION:Europe/Warsaw',
      'BEGIN:DAYLIGHT',
      'TZOFFSETFROM:+0100',
      'TZOFFSETTO:+0200',
      'TZNAME:CEST',
      'DTSTART:19700329T020000',
      'RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU',
      'END:DAYLIGHT',
      'BEGIN:STANDARD',
      'TZOFFSETFROM:+0200',
      'TZOFFSETTO:+0100',
      'TZNAME:CET',
      'DTSTART:19701025T030000',
      'RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU',
      'END:STANDARD',
      'END:VTIMEZONE',
    ].join('\r\n') + '\r\n';

    for (const shift of shifts) {
      const endDate = new Date(shift.date);
      if (shift.endTime <= shift.startTime) {
        endDate.setUTCDate(endDate.getUTCDate() + 1);
      }

      icsContent += [
        'BEGIN:VEVENT',
        `UID:${shift.id}@system.pl`,
        `DTSTAMP:${new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d{3}Z$/, 'Z')}`,
        `DTSTART;TZID=Europe/Warsaw:${formatLocalDateTime(shift.date, shift.startTime)}`,
        `DTEND;TZID=Europe/Warsaw:${formatLocalDateTime(endDate, shift.endTime)}`,
        `SUMMARY:Zmiana robocza (${shift.startTime}-${shift.endTime})`,
        'END:VEVENT',
      ].join('\r\n') + '\r\n';
    }

    icsContent += 'END:VCALENDAR';
    return icsContent;
  }
}
