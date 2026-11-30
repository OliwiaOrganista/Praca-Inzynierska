import { ConflictException, Injectable, NotFoundException, UnauthorizedException } from '@nestjs/common';
import { Prisma } from '@prisma/client';
import * as bcrypt from 'bcryptjs';
import { PrismaService } from '../prisma/prisma.service';
import { ChangePasswordDto } from './dto/change-password.dto';
import { CreateSupportIssueDto } from './dto/create-support-issue.dto';
import { CreateEmployeeDto } from './dto/create-employee.dto';

@Injectable()
export class UsersService {
  constructor(private readonly prisma: PrismaService) {}

  findByEmail(email: string) {
    return this.prisma.user.findUnique({ where: { email } });
  }

  findById(id: string) {
    return this.prisma.user.findUnique({ where: { id } });
  }

  listByRole(role?: string) {
    return this.prisma.user.findMany({ where: role ? { role: role as never } : undefined });
  }

  listEmployeesForScheduling() {
    return this.prisma.user.findMany({
      where: { role: 'EMPLOYEE' },
      select: { id: true, firstName: true, lastName: true },
      orderBy: [{ lastName: 'asc' }, { firstName: 'asc' }],
    });
  }

  getPreferences(userId: string) {
    return this.prisma.user.findUniqueOrThrow({
      where: { id: userId },
      select: { notificationsMuted: true },
    });
  }

  updateNotificationPreferences(userId: string, notificationsMuted: boolean) {
    return this.prisma.user.update({
      where: { id: userId },
      data: { notificationsMuted },
      select: { notificationsMuted: true },
    });
  }

  async changePassword(userId: string, dto: ChangePasswordDto) {
    const user = await this.prisma.user.findUnique({ where: { id: userId } });
    if (!user) {
      throw new NotFoundException('Nie znaleziono konta użytkownika.');
    }

    const currentPasswordMatches = await bcrypt.compare(dto.currentPassword, user.passwordHash);
    if (!currentPasswordMatches) {
      throw new UnauthorizedException('Aktualne hasło jest nieprawidłowe.');
    }

    const passwordHash = await bcrypt.hash(dto.newPassword, 10);
    await this.prisma.user.update({
      where: { id: userId },
      data: { passwordHash },
    });
    return { success: true };
  }

  createSupportIssue(userId: string, dto: CreateSupportIssueDto) {
    return this.prisma.supportIssue.create({
      data: {
        userId,
        subject: dto.subject,
        description: dto.description,
      },
      select: { id: true, subject: true, status: true, createdAt: true },
    });
  }

  listSupportIssues() {
    return this.prisma.supportIssue.findMany({
      include: {
        user: { select: { email: true, firstName: true, lastName: true } },
      },
      orderBy: { createdAt: 'desc' },
    });
  }

  async createEmployee(employee: CreateEmployeeDto) {
    const passwordHash = await bcrypt.hash(employee.password, 10);

    try {
      return await this.prisma.user.create({
        data: {
          firstName: employee.firstName,
          lastName: employee.lastName,
          email: employee.email,
          passwordHash,
          role: 'EMPLOYEE',
        },
        select: { id: true, firstName: true, lastName: true, email: true, role: true },
      });
    } catch (error) {
      if (error instanceof Prisma.PrismaClientKnownRequestError && error.code === 'P2002') {
        throw new ConflictException('Ten adres e-mail jest już używany.');
      }
      throw error;
    }
  }
}
