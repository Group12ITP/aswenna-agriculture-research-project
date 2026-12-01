import mongoose from 'mongoose';

const period = new mongoose.Schema({
  day: { type: String, required: true },
  start: { type: String, required: true },
  end: { type: String, required: true },
}, { _id: false });

// Each saved revision is also the audit record. A single insert commits both.
const schema = new mongoose.Schema({
  officerId: { type: mongoose.Schema.Types.ObjectId, required: true },
  revision: { type: Number, required: true },
  clientRequestId: { type: String, required: true },
  hours: { type: [period], required: true },
  unavailableUntil: { type: Date, default: null },
}, { timestamps: { createdAt: true, updatedAt: false } });

schema.index({ officerId: 1, revision: -1 }, { unique: true });
schema.index({ officerId: 1, clientRequestId: 1 }, { unique: true });

export const CallAvailability = mongoose.model('CallAvailability', schema);
