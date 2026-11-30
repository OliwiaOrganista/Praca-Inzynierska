import { Body, Controller, Get, Patch, Post, Req, UseGuards } from '@nestjs/common';
import { JwtAuthGuard } from '../auth/guards/jwt-auth.guard';
import { Roles } from '../common/roles.decorator';
import { RolesGuard } from '../common/roles.guard';
import { ChangePasswordDto } from './dto/change-password.dto';
import { CreateSupportIssueDto } from './dto/create-support-issue.dto';
import { CreateEmployeeDto } from './dto/create-employee.dto';
import { UpdateNotificationPreferencesDto } from './dto/update-notification-preferences.dto';
import { UsersService } from './users.service';

@Controller('users')
@UseGuards(JwtAuthGuard, RolesGuard)
export class UsersController {
  constructor(private readonly usersService: UsersService) {}

  @Get('employees')
  @Roles('MANAGER', 'ADMIN')
  listEmployees() {
    return this.usersService.listEmployeesForScheduling();
  }

  @Post()
  @Roles('MANAGER', 'ADMIN')
  createEmployee(@Body() employee: CreateEmployeeDto) {
    return this.usersService.createEmployee(employee);
  }

  @Get('me/preferences')
  getMyPreferences(@Req() req: any) {
    return this.usersService.getPreferences(req.user.id);
  }

  @Patch('me/preferences')
  updateMyPreferences(@Req() req: any, @Body() dto: UpdateNotificationPreferencesDto) {
    return this.usersService.updateNotificationPreferences(req.user.id, dto.notificationsMuted);
  }

  @Patch('me/password')
  changeMyPassword(@Req() req: any, @Body() dto: ChangePasswordDto) {
    return this.usersService.changePassword(req.user.id, dto);
  }

  @Post('me/support-issues')
  reportIssue(@Req() req: any, @Body() dto: CreateSupportIssueDto) {
    return this.usersService.createSupportIssue(req.user.id, dto);
  }

  @Get('support-issues')
  @Roles('ADMIN')
  listSupportIssues() {
    return this.usersService.listSupportIssues();
  }
}
