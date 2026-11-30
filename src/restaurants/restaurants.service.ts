import { BadRequestException, ConflictException, Injectable } from '@nestjs/common';
import { Prisma } from '@prisma/client';
import { PrismaService } from '../prisma/prisma.service';
import { CreateRestaurantDto } from './dto/create-restaurant.dto';

@Injectable()
export class RestaurantsService {
  constructor(private readonly prisma: PrismaService) {}

  list() {
    return this.prisma.restaurant.findMany({ orderBy: { name: 'asc' } });
  }

  async create(dto: CreateRestaurantDto) {
    const name = dto.name.trim();
    if (!name) {
      throw new BadRequestException('Podaj nazwę restauracji.');
    }

    try {
      return await this.prisma.restaurant.create({ data: { name } });
    } catch (error) {
      if (error instanceof Prisma.PrismaClientKnownRequestError && error.code === 'P2002') {
        throw new ConflictException('Restauracja o tej nazwie już istnieje.');
      }
      throw error;
    }
  }
}
